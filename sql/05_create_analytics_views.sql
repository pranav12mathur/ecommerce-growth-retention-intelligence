-- =============================================================================
-- 05_create_analytics_views.sql
-- Purpose: Create 9 reusable, join-safe analytical views in `analytics`.
--
-- Golden Rule Enforced:
--   Child fact tables (items, payments, reviews) are ALWAYS pre-aggregated
--   independently to 1 row per order_id BEFORE joining to fact_orders.
--   This eliminates row multiplication and double-counting completely.
--
-- KPI Definitions:
--   - merchandise_revenue (product_value) : SUM(fact_order_items.price)
--   - freight_revenue (freight_value)     : SUM(fact_order_items.freight_value)
--   - total_order_merchandise_value (GMV) : SUM(price + freight_value)
--   - payment_value                       : SUM(fact_payments.payment_value)
--   - delivery_delay_days                 : delivered_date - estimated_date (calendar days)
--   - On Time                             : delivered_date <= estimated_date
--   - Late                                : delivered_date > estimated_date
--   - Primary analysis window             : 2017-01-01 to 2018-08-31 (is_core_window = TRUE)
-- =============================================================================

-- Drop in reverse dependency order
DROP VIEW IF EXISTS analytics.vw_review_performance CASCADE;
DROP VIEW IF EXISTS analytics.vw_geographic_performance CASCADE;
DROP VIEW IF EXISTS analytics.vw_seller_performance CASCADE;
DROP VIEW IF EXISTS analytics.vw_category_performance CASCADE;
DROP VIEW IF EXISTS analytics.vw_delivery_performance CASCADE;
DROP VIEW IF EXISTS analytics.vw_customer_retention CASCADE;
DROP VIEW IF EXISTS analytics.vw_customer_metrics CASCADE;
DROP VIEW IF EXISTS analytics.vw_monthly_performance CASCADE;
DROP VIEW IF EXISTS analytics.vw_order_summary CASCADE;

-- -----------------------------------------------------------------------------
-- 1. analytics.vw_order_summary | Grain: 1 row per order_id (99,441 rows)
-- -----------------------------------------------------------------------------
CREATE VIEW analytics.vw_order_summary AS
WITH item_agg AS (
    SELECT
        order_id,
        COUNT(*)                                     AS item_count,
        COUNT(DISTINCT product_id)                   AS distinct_product_count,
        COUNT(DISTINCT seller_id)                    AS distinct_seller_count,
        SUM(price)                                   AS product_value,
        SUM(freight_value)                           AS freight_value,
        SUM(price + freight_value)                   AS total_order_merchandise_value,
        BOOL_OR(is_shipping_limit_outlier)           AS has_shipping_limit_outlier,
        BOOL_OR(is_zero_freight)                     AS has_zero_freight
    FROM warehouse.fact_order_items
    GROUP BY order_id
),
payment_agg AS (
    SELECT
        order_id,
        COUNT(*)                                     AS payment_transaction_count,
        SUM(payment_value)                           AS payment_value,
        MAX(payment_installments)                    AS max_installments,
        (ARRAY_AGG(payment_type ORDER BY payment_value DESC, payment_sequential ASC))[1]
                                                     AS primary_payment_type,
        BOOL_OR(is_payment_type_undefined)           AS has_undefined_payment,
        BOOL_OR(is_zero_payment_value)               AS has_zero_payment,
        BOOL_OR(is_invalid_installments)             AS has_invalid_installments
    FROM warehouse.fact_payments
    GROUP BY order_id
),
review_agg AS (
    SELECT
        order_id,
        COUNT(*)                                     AS review_count,
        ROUND(AVG(review_score)::NUMERIC, 2)         AS avg_review_score,
        MIN(review_score)                            AS min_review_score,
        MAX(review_score)                            AS max_review_score,
        BOOL_OR(is_review_before_purchase)           AS has_review_before_purchase,
        BOOL_OR(is_review_before_delivery)           AS has_review_before_delivery
    FROM warehouse.fact_reviews
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    c.customer_zip_code_prefix,
    c.customer_city,
    c.customer_state,
    c.has_geo_match,
    o.order_status,
    o.order_purchase_timestamp,
    d.full_date                                      AS purchase_date,
    d.year_month                                     AS purchase_year_month,
    d.year                                           AS purchase_year,
    d.quarter                                        AS purchase_quarter,
    o.order_approved_at,
    o.order_delivered_carrier_date,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,

    -- Delivery metrics (NULL when not validly delivered)
    CASE
        WHEN o.order_delivered_customer_date IS NOT NULL
         AND o.order_delivered_customer_date >= o.order_purchase_timestamp
        THEN ROUND(EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_purchase_timestamp)) / 86400.0, 2)
    END                                              AS actual_delivery_days,
    ROUND(EXTRACT(EPOCH FROM (o.order_estimated_delivery_date - o.order_purchase_timestamp)) / 86400.0, 2)
                                                     AS estimated_delivery_days,
    CASE
        WHEN o.order_status = 'delivered'
         AND o.order_delivered_customer_date IS NOT NULL
        THEN (o.order_delivered_customer_date::DATE - o.order_estimated_delivery_date::DATE)
    END                                              AS delivery_delay_days,
    CASE
        WHEN o.order_status = 'canceled' AND o.order_delivered_customer_date IS NOT NULL
            THEN 'Anomaly: Canceled w/ Delivery Date'
        WHEN o.order_status = 'delivered' AND o.order_delivered_customer_date IS NULL
            THEN 'Delivered - Missing Date'
        WHEN o.order_status = 'delivered' AND o.is_delivered_before_carrier
            THEN 'Anomaly: Delivered Before Carrier'
        WHEN o.order_status = 'delivered'
         AND o.order_delivered_customer_date::DATE <= o.order_estimated_delivery_date::DATE
            THEN 'On Time'
        WHEN o.order_status = 'delivered'
         AND o.order_delivered_customer_date::DATE > o.order_estimated_delivery_date::DATE
            THEN 'Late'
        ELSE 'Not Delivered'
    END                                              AS delivery_status,

    -- Pre-aggregated item metrics
    (i.order_id IS NOT NULL)                         AS has_items,
    COALESCE(i.item_count, 0)                        AS item_count,
    COALESCE(i.distinct_product_count, 0)            AS distinct_product_count,
    COALESCE(i.distinct_seller_count, 0)             AS distinct_seller_count,
    COALESCE(i.product_value, 0.00)                  AS product_value,
    COALESCE(i.freight_value, 0.00)                  AS freight_value,
    COALESCE(i.total_order_merchandise_value, 0.00)  AS total_order_merchandise_value,

    -- Pre-aggregated payment metrics (NULL payment_value when no payment row exists)
    (p.order_id IS NOT NULL)                         AS has_payment,
    COALESCE(p.payment_transaction_count, 0)         AS payment_transaction_count,
    p.primary_payment_type,
    p.max_installments,
    p.payment_value,
    CASE
        WHEN i.order_id IS NOT NULL AND p.order_id IS NOT NULL
        THEN (p.payment_value - i.total_order_merchandise_value)
    END                                              AS payment_minus_merchandise_diff,

    -- Pre-aggregated review metrics
    (r.order_id IS NOT NULL)                         AS has_review,
    COALESCE(r.review_count, 0)                      AS review_count,
    r.avg_review_score,
    r.min_review_score,
    r.max_review_score,

    -- Data quality & window flags
    o.is_core_window,
    o.has_lifecycle_anomaly,
    o.is_delivered_missing_date,
    o.is_delivered_missing_carrier_date,
    o.is_delivered_missing_approved_at,
    o.is_canceled_with_delivery_date,
    o.is_carrier_before_purchase,
    o.is_carrier_before_approved,
    o.is_delivered_before_carrier,
    COALESCE(i.has_shipping_limit_outlier, FALSE)    AS has_shipping_limit_outlier,
    COALESCE(i.has_zero_freight, FALSE)              AS has_zero_freight,
    COALESCE(p.has_undefined_payment, FALSE)         AS has_undefined_payment,
    COALESCE(p.has_zero_payment, FALSE)              AS has_zero_payment,
    COALESCE(p.has_invalid_installments, FALSE)      AS has_invalid_installments,
    COALESCE(r.has_review_before_purchase, FALSE)    AS has_review_before_purchase,
    COALESCE(r.has_review_before_delivery, FALSE)    AS has_review_before_delivery
FROM warehouse.fact_orders o
JOIN warehouse.dim_customer c
    ON o.customer_id = c.customer_id
JOIN warehouse.dim_date d
    ON o.purchase_date_key = d.date_key
LEFT JOIN item_agg i
    ON o.order_id = i.order_id
LEFT JOIN payment_agg p
    ON o.order_id = p.order_id
LEFT JOIN review_agg r
    ON o.order_id = r.order_id;

-- -----------------------------------------------------------------------------
-- 2. analytics.vw_monthly_performance
--    Grain: 1 row per purchase_year_month (delivered orders only, all months kept
--    with is_core_window flag so analysts can filter 2017-01..2018-08 explicitly).
-- -----------------------------------------------------------------------------
CREATE VIEW analytics.vw_monthly_performance AS
WITH monthly AS (
    SELECT
        purchase_year_month,
        purchase_year,
        purchase_quarter,
        BOOL_AND(is_core_window)                     AS is_core_window,
        COUNT(*)                                     AS delivered_orders,
        COUNT(DISTINCT customer_unique_id)           AS unique_customers,
        SUM(item_count)                              AS items_sold,
        SUM(product_value)                           AS merchandise_revenue,
        SUM(freight_value)                           AS freight_revenue,
        SUM(total_order_merchandise_value)           AS gross_merchandise_value,
        SUM(COALESCE(payment_value, 0))              AS payment_value,
        ROUND(SUM(product_value) / NULLIF(COUNT(*), 0), 2) AS aov_merchandise,
        ROUND(SUM(total_order_merchandise_value) / NULLIF(COUNT(*), 0), 2) AS aov_gmv,
        ROUND(AVG(avg_review_score), 2)              AS avg_review_score
    FROM analytics.vw_order_summary
    WHERE order_status = 'delivered'
    GROUP BY purchase_year_month, purchase_year, purchase_quarter
)
SELECT
    *,
    CASE
        WHEN is_core_window AND LAG(is_core_window) OVER (ORDER BY purchase_year_month)
        THEN LAG(merchandise_revenue) OVER (ORDER BY purchase_year_month)
    END AS prev_month_merchandise_revenue,
    CASE
        WHEN is_core_window AND LAG(is_core_window) OVER (ORDER BY purchase_year_month)
        THEN ROUND(
            (merchandise_revenue - LAG(merchandise_revenue) OVER (ORDER BY purchase_year_month))
            * 100.0 / NULLIF(LAG(merchandise_revenue) OVER (ORDER BY purchase_year_month), 0),
            2
        )
    END AS mom_merchandise_growth_pct,
    CASE
        WHEN is_core_window AND LAG(is_core_window) OVER (ORDER BY purchase_year_month)
        THEN ROUND(
            (delivered_orders - LAG(delivered_orders) OVER (ORDER BY purchase_year_month))
            * 100.0 / NULLIF(LAG(delivered_orders) OVER (ORDER BY purchase_year_month), 0),
            2
        )
    END AS mom_orders_growth_pct
FROM monthly
ORDER BY purchase_year_month;

-- -----------------------------------------------------------------------------
-- 3. analytics.vw_customer_metrics | Grain: 1 row per customer_unique_id
--    Includes BOTH all-status order count AND delivered-only metrics, plus a
--    flag detecting <24h repeat orders (split-checkout sensitivity check!).
-- -----------------------------------------------------------------------------
CREATE VIEW analytics.vw_customer_metrics AS
WITH ordered_deliv AS (
    SELECT
        c.customer_unique_id,
        o.order_purchase_timestamp,
        LAG(o.order_purchase_timestamp) OVER (
            PARTITION BY c.customer_unique_id
            ORDER BY o.order_purchase_timestamp, o.order_id
        ) AS prev_order_ts
    FROM warehouse.fact_orders o
    JOIN warehouse.dim_customer c
        ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
),
gap_stats AS (
    SELECT
        customer_unique_id,
        MIN(EXTRACT(EPOCH FROM (order_purchase_timestamp - prev_order_ts)) / 3600.0) AS min_gap_hours,
        MAX(EXTRACT(EPOCH FROM (order_purchase_timestamp - prev_order_ts)) / 86400.0) AS max_gap_days,
        BOOL_OR((order_purchase_timestamp - prev_order_ts) < INTERVAL '24 hours')     AS has_sub_24h_repeat,
        BOOL_OR((order_purchase_timestamp - prev_order_ts) >= INTERVAL '24 hours')    AS has_multiday_repeat
    FROM ordered_deliv
    WHERE prev_order_ts IS NOT NULL
    GROUP BY customer_unique_id
),
primary_state AS (
    SELECT
        c.customer_unique_id,
        c.customer_state,
        ROW_NUMBER() OVER (
            PARTITION BY c.customer_unique_id
            ORDER BY COUNT(*) DESC, MAX(o.order_purchase_timestamp) DESC
        ) AS rn
    FROM warehouse.fact_orders o
    JOIN warehouse.dim_customer c
        ON o.customer_id = c.customer_id
    GROUP BY c.customer_unique_id, c.customer_state
)
SELECT
    os.customer_unique_id,
    ps.customer_state                                AS primary_customer_state,
    COUNT(*)                                         AS total_orders_all_statuses,
    COUNT(*) FILTER (WHERE os.order_status = 'delivered') AS delivered_orders,
    MIN(os.order_purchase_timestamp) FILTER (WHERE os.order_status = 'delivered') AS first_delivered_order_ts,
    MAX(os.order_purchase_timestamp) FILTER (WHERE os.order_status = 'delivered') AS last_delivered_order_ts,
    SUM(os.item_count) FILTER (WHERE os.order_status = 'delivered')               AS delivered_items_bought,
    COALESCE(SUM(os.product_value) FILTER (WHERE os.order_status = 'delivered'), 0.00) AS total_merchandise_spend,
    COALESCE(SUM(os.freight_value) FILTER (WHERE os.order_status = 'delivered'), 0.00) AS total_freight_spend,
    COALESCE(SUM(os.total_order_merchandise_value) FILTER (WHERE os.order_status = 'delivered'), 0.00) AS total_gmv_spend,
    COALESCE(SUM(os.payment_value) FILTER (WHERE os.order_status = 'delivered'), 0.00) AS total_payment_spend,
    ROUND(
        SUM(os.product_value) FILTER (WHERE os.order_status = 'delivered')
        / NULLIF(COUNT(*) FILTER (WHERE os.order_status = 'delivered'), 0),
        2
    )                                                AS avg_delivered_order_value,
    ROUND(AVG(os.avg_review_score) FILTER (WHERE os.order_status = 'delivered'), 2) AS avg_review_score,
    CASE
        WHEN COUNT(*) FILTER (WHERE os.order_status = 'delivered') >= 2 THEN 'Repeat'
        WHEN COUNT(*) FILTER (WHERE os.order_status = 'delivered') = 1  THEN 'One-Time'
        ELSE 'No Delivered Order'
    END                                              AS customer_type_delivered,
    COALESCE(gs.has_sub_24h_repeat, FALSE)           AS has_sub_24h_repeat,
    COALESCE(gs.has_multiday_repeat, FALSE)          AS is_true_multiday_repeat,
    ROUND(gs.min_gap_hours::NUMERIC, 2)              AS min_repeat_gap_hours,
    ROUND(gs.max_gap_days::NUMERIC, 2)               AS max_repeat_gap_days
FROM analytics.vw_order_summary os
LEFT JOIN gap_stats gs
    ON os.customer_unique_id = gs.customer_unique_id
LEFT JOIN primary_state ps
    ON os.customer_unique_id = ps.customer_unique_id AND ps.rn = 1
GROUP BY
    os.customer_unique_id,
    ps.customer_state,
    gs.has_sub_24h_repeat,
    gs.has_multiday_repeat,
    gs.min_gap_hours,
    gs.max_gap_days;

-- -----------------------------------------------------------------------------
-- 4. analytics.vw_customer_retention
--    Grain: 1 row per (cohort_month, month_number)
--    Population: Delivered orders inside core window (2017-01 to 2018-08).
-- -----------------------------------------------------------------------------
CREATE VIEW analytics.vw_customer_retention AS
WITH cust_orders AS (
    SELECT
        customer_unique_id,
        DATE_TRUNC('month', order_purchase_timestamp)::DATE AS order_month,
        product_value
    FROM analytics.vw_order_summary
    WHERE order_status = 'delivered'
      AND is_core_window = TRUE
),
cohorts AS (
    SELECT
        customer_unique_id,
        MIN(order_month) AS cohort_month
    FROM cust_orders
    GROUP BY customer_unique_id
),
cohort_activity AS (
    SELECT
        c.cohort_month,
        (
            (EXTRACT(YEAR FROM o.order_month) - EXTRACT(YEAR FROM c.cohort_month)) * 12
            + (EXTRACT(MONTH FROM o.order_month) - EXTRACT(MONTH FROM c.cohort_month))
        )::INTEGER AS month_number,
        o.customer_unique_id,
        o.product_value
    FROM cust_orders o
    JOIN cohorts c
        ON o.customer_unique_id = c.customer_unique_id
),
cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(DISTINCT customer_unique_id) AS cohort_size
    FROM cohorts
    GROUP BY cohort_month
)
SELECT
    TO_CHAR(ca.cohort_month, 'YYYY-MM')              AS cohort_year_month,
    ca.cohort_month,
    ca.month_number,
    cs.cohort_size,
    COUNT(DISTINCT ca.customer_unique_id)            AS active_customers,
    ROUND(
        COUNT(DISTINCT ca.customer_unique_id) * 100.0 / NULLIF(cs.cohort_size, 0),
        2
    )                                                AS retention_rate_pct,
    SUM(ca.product_value)                            AS cohort_merchandise_revenue
FROM cohort_activity ca
JOIN cohort_sizes cs
    ON ca.cohort_month = cs.cohort_month
GROUP BY ca.cohort_month, ca.month_number, cs.cohort_size
ORDER BY ca.cohort_month, ca.month_number;

-- -----------------------------------------------------------------------------
-- 5. analytics.vw_delivery_performance
--    Grain: 1 row per delivered order WITH valid non-negative delivery timeline
--    (excludes 8 missing delivery dates & 23 delivered < carrier anomalies).
-- -----------------------------------------------------------------------------
CREATE VIEW analytics.vw_delivery_performance AS
WITH primary_seller AS (
    SELECT
        oi.order_id,
        s.seller_state,
        ROW_NUMBER() OVER (
            PARTITION BY oi.order_id
            ORDER BY SUM(oi.price) DESC, oi.seller_id ASC
        ) AS rn
    FROM warehouse.fact_order_items oi
    JOIN warehouse.dim_seller s
        ON oi.seller_id = s.seller_id
    GROUP BY oi.order_id, oi.seller_id, s.seller_state
)
SELECT
    os.order_id,
    os.purchase_year_month,
    os.is_core_window,
    os.customer_state,
    ps.seller_state                                  AS primary_seller_state,
    (os.customer_state = ps.seller_state)            AS is_same_state_delivery,
    os.distinct_seller_count,
    os.order_purchase_timestamp,
    os.order_delivered_carrier_date,
    os.order_delivered_customer_date,
    os.order_estimated_delivery_date,
    os.actual_delivery_days,
    os.estimated_delivery_days,
    os.delivery_delay_days,
    os.delivery_status,
    CASE
        WHEN os.delivery_delay_days <= -7 THEN 'Early (7+ days)'
        WHEN os.delivery_delay_days < 0   THEN 'Early (1-6 days)'
        WHEN os.delivery_delay_days = 0   THEN 'Exact Due Date'
        WHEN os.delivery_delay_days <= 3  THEN 'Late (1-3 days)'
        WHEN os.delivery_delay_days <= 7  THEN 'Late (4-7 days)'
        WHEN os.delivery_delay_days <= 14 THEN 'Late (8-14 days)'
        ELSE 'Late (15+ days)'
    END                                              AS delivery_delay_bucket,
    os.avg_review_score,
    os.has_review_before_delivery,
    os.is_carrier_before_purchase,
    os.is_carrier_before_approved
FROM analytics.vw_order_summary os
LEFT JOIN primary_seller ps
    ON os.order_id = ps.order_id AND ps.rn = 1
WHERE os.order_status = 'delivered'
  AND os.order_delivered_customer_date IS NOT NULL
  AND NOT os.is_delivered_before_carrier;

-- -----------------------------------------------------------------------------
-- 6. analytics.vw_category_performance | Grain: 1 row per product_category_display
--    Population: Delivered orders (all history & core window metrics provided).
-- -----------------------------------------------------------------------------
CREATE VIEW analytics.vw_category_performance AS
WITH base AS (
    SELECT
        p.product_category_display,
        p.product_category_name,
        p.product_category_name_english,
        oi.order_id,
        oi.price,
        oi.freight_value,
        os.delivery_status,
        os.avg_review_score
    FROM warehouse.fact_order_items oi
    JOIN analytics.vw_order_summary os
        ON oi.order_id = os.order_id
    JOIN warehouse.dim_product p
        ON oi.product_id = p.product_id
    WHERE os.order_status = 'delivered'
),
cat_agg AS (
    SELECT
        product_category_display,
        product_category_name,
        product_category_name_english,
        COUNT(*)                                     AS items_sold,
        COUNT(DISTINCT order_id)                     AS distinct_orders,
        SUM(price)                                   AS merchandise_revenue,
        SUM(freight_value)                           AS freight_revenue,
        SUM(price + freight_value)                   AS gross_merchandise_value,
        ROUND(AVG(price), 2)                         AS avg_item_price,
        ROUND(
            COUNT(DISTINCT order_id) FILTER (WHERE delivery_status = 'Late') * 100.0
            / NULLIF(COUNT(DISTINCT order_id) FILTER (WHERE delivery_status IN ('On Time', 'Late')), 0),
            2
        )                                            AS late_delivery_pct,
        ROUND(AVG(avg_review_score), 2)              AS avg_order_review_score
    FROM base
    GROUP BY product_category_display, product_category_name, product_category_name_english
)
SELECT
    *,
    ROUND(
        merchandise_revenue * 100.0 / NULLIF(SUM(merchandise_revenue) OVER (), 0),
        2
    ) AS revenue_share_pct
FROM cat_agg
ORDER BY merchandise_revenue DESC;

-- -----------------------------------------------------------------------------
-- 7. analytics.vw_seller_performance | Grain: 1 row per seller_id
--    Note: Multi-seller orders (1,278) share an order-level review score.
-- -----------------------------------------------------------------------------
CREATE VIEW analytics.vw_seller_performance AS
WITH seller_items AS (
    SELECT
        oi.seller_id,
        oi.order_id,
        oi.price,
        oi.freight_value,
        oi.shipping_limit_date,
        oi.is_shipping_limit_outlier,
        os.order_delivered_carrier_date,
        os.order_status,
        os.purchase_year_month,
        os.delivery_status,
        os.avg_review_score
    FROM warehouse.fact_order_items oi
    JOIN analytics.vw_order_summary os
        ON oi.order_id = os.order_id
)
SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,
    s.is_seller_city_cleaned_or_suspect,
    COUNT(*) FILTER (WHERE si.order_status = 'delivered') AS delivered_items_sold,
    COUNT(DISTINCT si.order_id) FILTER (WHERE si.order_status = 'delivered') AS delivered_orders,
    COUNT(DISTINCT si.order_id) FILTER (WHERE si.order_status = 'canceled')  AS canceled_orders,
    COUNT(DISTINCT si.purchase_year_month) FILTER (WHERE si.order_status = 'delivered') AS active_months,
    COALESCE(SUM(si.price) FILTER (WHERE si.order_status = 'delivered'), 0.00) AS merchandise_revenue,
    COALESCE(SUM(si.freight_value) FILTER (WHERE si.order_status = 'delivered'), 0.00) AS freight_revenue,
    COALESCE(SUM(si.price + si.freight_value) FILTER (WHERE si.order_status = 'delivered'), 0.00) AS gross_merchandise_value,
    ROUND(
        COUNT(*) FILTER (
            WHERE si.order_status = 'delivered'
              AND NOT si.is_shipping_limit_outlier
              AND si.order_delivered_carrier_date IS NOT NULL
              AND si.order_delivered_carrier_date > si.shipping_limit_date
        ) * 100.0
        / NULLIF(
            COUNT(*) FILTER (
                WHERE si.order_status = 'delivered'
                  AND NOT si.is_shipping_limit_outlier
                  AND si.order_delivered_carrier_date IS NOT NULL
            ), 0
        ),
        2
    )                                                AS late_dispatch_pct,
    ROUND(
        COUNT(DISTINCT si.order_id) FILTER (WHERE si.delivery_status = 'Late') * 100.0
        / NULLIF(COUNT(DISTINCT si.order_id) FILTER (WHERE si.delivery_status IN ('On Time', 'Late')), 0),
        2
    )                                                AS late_delivery_pct,
    ROUND(AVG(si.avg_review_score) FILTER (WHERE si.order_status = 'delivered'), 2) AS avg_order_review_score
FROM warehouse.dim_seller s
LEFT JOIN seller_items si
    ON s.seller_id = si.seller_id
GROUP BY s.seller_id, s.seller_city, s.seller_state, s.is_seller_city_cleaned_or_suspect;

-- -----------------------------------------------------------------------------
-- 8. analytics.vw_geographic_performance | Grain: 1 row per customer_state
-- -----------------------------------------------------------------------------
CREATE VIEW analytics.vw_geographic_performance AS
WITH state_cust AS (
    SELECT
        customer_unique_id,
        primary_customer_state AS customer_state,
        delivered_orders
    FROM analytics.vw_customer_metrics
    WHERE delivered_orders > 0
),
state_repeat AS (
    SELECT
        customer_state,
        COUNT(*)                                         AS unique_delivered_customers,
        COUNT(*) FILTER (WHERE delivered_orders >= 2)    AS repeat_customers
    FROM state_cust
    GROUP BY customer_state
)
SELECT
    os.customer_state,
    sr.unique_delivered_customers,
    sr.repeat_customers,
    ROUND(sr.repeat_customers * 100.0 / NULLIF(sr.unique_delivered_customers, 0), 2) AS repeat_rate_pct,
    COUNT(*)                                         AS delivered_orders,
    SUM(os.item_count)                               AS items_sold,
    SUM(os.product_value)                            AS merchandise_revenue,
    SUM(os.freight_value)                            AS freight_revenue,
    SUM(os.total_order_merchandise_value)            AS gross_merchandise_value,
    SUM(COALESCE(os.payment_value, 0))               AS payment_value,
    ROUND(SUM(os.product_value) / NULLIF(COUNT(*), 0), 2) AS aov_merchandise,
    ROUND(
        AVG(os.actual_delivery_days) FILTER (WHERE NOT os.is_delivered_before_carrier AND os.actual_delivery_days IS NOT NULL),
        2
    )                                                AS avg_delivery_days,
    ROUND(
        COUNT(*) FILTER (WHERE os.delivery_status = 'Late') * 100.0
        / NULLIF(COUNT(*) FILTER (WHERE os.delivery_status IN ('On Time', 'Late')), 0),
        2
    )                                                AS late_delivery_pct,
    ROUND(AVG(os.avg_review_score), 2)               AS avg_review_score
FROM analytics.vw_order_summary os
JOIN state_repeat sr
    ON os.customer_state = sr.customer_state
WHERE os.order_status = 'delivered'
GROUP BY os.customer_state, sr.unique_delivered_customers, sr.repeat_customers
ORDER BY merchandise_revenue DESC;

-- -----------------------------------------------------------------------------
-- 9. analytics.vw_review_performance | Grain: 1 row per (review_id, order_id)
-- -----------------------------------------------------------------------------
CREATE VIEW analytics.vw_review_performance AS
SELECT
    r.review_id,
    r.order_id,
    r.review_score,
    r.has_comment_title,
    r.has_comment_message,
    r.review_creation_date,
    r.review_answer_timestamp,
    ROUND(EXTRACT(EPOCH FROM (r.review_answer_timestamp - r.review_creation_date)) / 3600.0, 2) AS response_hours,
    r.is_shared_review_id,
    r.is_multi_review_order,
    r.is_review_before_purchase,
    r.is_review_before_delivery,
    os.order_status,
    os.is_core_window,
    os.purchase_year_month,
    os.customer_state,
    os.delivery_status,
    os.delivery_delay_days,
    CASE
        WHEN os.delivery_status = 'On Time' AND os.delivery_delay_days <= -7 THEN 'Early (7+ days)'
        WHEN os.delivery_status = 'On Time' AND os.delivery_delay_days < 0   THEN 'Early (1-6 days)'
        WHEN os.delivery_status = 'On Time' AND os.delivery_delay_days = 0   THEN 'Exact Due Date'
        WHEN os.delivery_status = 'Late'    AND os.delivery_delay_days <= 3  THEN 'Late (1-3 days)'
        WHEN os.delivery_status = 'Late'    AND os.delivery_delay_days <= 7  THEN 'Late (4-7 days)'
        WHEN os.delivery_status = 'Late'    AND os.delivery_delay_days <= 14 THEN 'Late (8-14 days)'
        WHEN os.delivery_status = 'Late'    AND os.delivery_delay_days > 14  THEN 'Late (15+ days)'
        ELSE os.delivery_status
    END                                              AS delivery_delay_bucket
FROM warehouse.fact_reviews r
JOIN analytics.vw_order_summary os
    ON r.order_id = os.order_id;
