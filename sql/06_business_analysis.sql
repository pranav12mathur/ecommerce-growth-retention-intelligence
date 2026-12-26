-- =============================================================================
-- 06_business_analysis.sql
-- Project: E-Commerce Growth & Customer Retention Intelligence
-- Purpose: 24 practical, interview-defensible business SQL queries
--          organized into Sections A through E.
--
-- KPI DEFINITIONS:
--   - Merchandise revenue : SUM(fact_order_items.price)          [excl. freight]
--   - Freight revenue     : SUM(fact_order_items.freight_value)
--   - GMV (item+freight)  : SUM(price + freight_value)
--   - Payment value       : SUM(fact_payments.payment_value)     [NOT profit!]
--   - AOV (merchandise)   : merchandise_revenue / qualifying delivered orders
--   - Repeat purchase rate: unique customers with >=2 delivered orders / total
--   - Delivery delay      : delivered_date - estimated_date (calendar days)
--   - On-time delivery    : delivered_date <= estimated_date
--   - Late delivery       : delivered_date > estimated_date
--   - Primary population  : delivered orders in core window (2017-01 to 2018-08)
--                           unless explicitly stated as all-history.
-- =============================================================================

-- =============================================================================
-- SECTION A: REVENUE AND GROWTH
-- =============================================================================

-- Q01: Executive KPI Baseline (Delivered, Core Window vs. All History)
SELECT 'Delivered - Core Window (2017-01 to 2018-08)' AS scope,
       COUNT(*)                                       AS delivered_orders,
       COUNT(DISTINCT customer_unique_id)             AS unique_customers,
       SUM(item_count)                                AS items_sold,
       SUM(product_value)                             AS merchandise_revenue,
       SUM(freight_value)                             AS freight_revenue,
       SUM(total_order_merchandise_value)             AS gmv_item_plus_freight,
       SUM(COALESCE(payment_value, 0))                AS payment_value,
       ROUND(SUM(product_value) / NULLIF(COUNT(*), 0), 2) AS aov_merchandise,
       ROUND(SUM(total_order_merchandise_value) / NULLIF(COUNT(*), 0), 2) AS aov_gmv
FROM analytics.vw_order_summary
WHERE order_status = 'delivered' AND is_core_window = TRUE
UNION ALL
SELECT 'Delivered - All History' AS scope,
       COUNT(*),
       COUNT(DISTINCT customer_unique_id),
       SUM(item_count),
       SUM(product_value),
       SUM(freight_value),
       SUM(total_order_merchandise_value),
       SUM(COALESCE(payment_value, 0)),
       ROUND(SUM(product_value) / NULLIF(COUNT(*), 0), 2),
       ROUND(SUM(total_order_merchandise_value) / NULLIF(COUNT(*), 0), 2)
FROM analytics.vw_order_summary
WHERE order_status = 'delivered';

-- Q02: Monthly Revenue, Orders, AOV & MoM Growth (Core Window 2017-01..2018-08)
SELECT
    purchase_year_month,
    delivered_orders,
    unique_customers,
    merchandise_revenue,
    freight_revenue,
    gross_merchandise_value,
    payment_value,
    aov_merchandise,
    mom_merchandise_growth_pct,
    mom_orders_growth_pct
FROM analytics.vw_monthly_performance
WHERE is_core_window = TRUE
ORDER BY purchase_year_month;

-- Q03: Cumulative Running Revenue & Peak Month Identification (CTE + Window)
WITH core_monthly AS (
    SELECT purchase_year_month, delivered_orders, merchandise_revenue
    FROM analytics.vw_monthly_performance
    WHERE is_core_window = TRUE
)
SELECT
    purchase_year_month,
    delivered_orders,
    merchandise_revenue,
    SUM(merchandise_revenue) OVER (ORDER BY purchase_year_month) AS cumulative_merchandise_revenue,
    RANK() OVER (ORDER BY merchandise_revenue DESC)              AS revenue_rank
FROM core_monthly
ORDER BY purchase_year_month;

-- Q04: Year-over-Year Monthly Comparison (Jan-Aug 2017 vs. Jan-Aug 2018)
WITH by_year_month AS (
    SELECT
        EXTRACT(MONTH FROM purchase_date)::INTEGER AS month_num,
        TRIM(TO_CHAR(purchase_date, 'Mon'))        AS month_label,
        EXTRACT(YEAR FROM purchase_date)::INTEGER  AS yr,
        COUNT(*)                                   AS orders,
        SUM(product_value)                         AS merchandise_revenue
    FROM analytics.vw_order_summary
    WHERE order_status = 'delivered'
      AND is_core_window = TRUE
      AND EXTRACT(MONTH FROM purchase_date) BETWEEN 1 AND 8
    GROUP BY 1, 2, 3
)
SELECT
    month_num,
    month_label,
    MAX(CASE WHEN yr = 2017 THEN orders END)               AS orders_2017,
    MAX(CASE WHEN yr = 2018 THEN orders END)               AS orders_2018,
    MAX(CASE WHEN yr = 2017 THEN merchandise_revenue END)  AS rev_2017,
    MAX(CASE WHEN yr = 2018 THEN merchandise_revenue END)  AS rev_2018,
    ROUND(
        (MAX(CASE WHEN yr = 2018 THEN merchandise_revenue END)
         - MAX(CASE WHEN yr = 2017 THEN merchandise_revenue END))
        * 100.0
        / NULLIF(MAX(CASE WHEN yr = 2017 THEN merchandise_revenue END), 0),
        2
    ) AS yoy_revenue_growth_pct
FROM by_year_month
GROUP BY month_num, month_label
ORDER BY month_num;

-- Q05: Seasonal Performance by Day of Week & Weekend vs. Weekday
SELECT
    d.day_of_week_iso,
    d.day_name,
    CASE WHEN d.is_weekend THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(*)                                                 AS delivered_orders,
    SUM(os.product_value)                                    AS merchandise_revenue,
    ROUND(AVG(os.product_value), 2)                          AS avg_order_value_merch,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2)       AS order_share_pct
FROM analytics.vw_order_summary os
JOIN warehouse.dim_date d
    ON os.purchase_date = d.full_date
WHERE os.order_status = 'delivered' AND os.is_core_window = TRUE
GROUP BY d.day_of_week_iso, d.day_name, d.is_weekend
ORDER BY d.day_of_week_iso;

-- =============================================================================
-- SECTION B: CUSTOMER INTELLIGENCE
-- =============================================================================

-- Q06: Unique Customers, New vs. Repeat Buyers & <24h Sensitivity Check
SELECT
    COUNT(*)                                                    AS unique_delivered_customers,
    COUNT(*) FILTER (WHERE delivered_orders = 1)                AS one_time_customers,
    COUNT(*) FILTER (WHERE delivered_orders >= 2)               AS repeat_customers_raw,
    ROUND(COUNT(*) FILTER (WHERE delivered_orders >= 2) * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                AS repeat_rate_raw_pct,
    COUNT(*) FILTER (WHERE is_true_multiday_repeat = TRUE)      AS repeat_customers_gt_24h,
    ROUND(COUNT(*) FILTER (WHERE is_true_multiday_repeat = TRUE) * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                AS repeat_rate_gt_24h_pct,
    COUNT(*) FILTER (WHERE has_sub_24h_repeat = TRUE AND is_true_multiday_repeat = FALSE)
                                                                AS sub_24h_only_repeat_customers
FROM analytics.vw_customer_metrics
WHERE delivered_orders > 0;

-- Q07: Monthly New vs. Repeat Orders (Delivered, Core Window)
WITH ranked_orders AS (
    SELECT
        order_id,
        customer_unique_id,
        purchase_year_month,
        product_value,
        ROW_NUMBER() OVER (
            PARTITION BY customer_unique_id
            ORDER BY order_purchase_timestamp, order_id
        ) AS customer_order_seq
    FROM analytics.vw_order_summary
    WHERE order_status = 'delivered'
)
SELECT
    purchase_year_month,
    COUNT(*)                                                     AS total_delivered_orders,
    COUNT(*) FILTER (WHERE customer_order_seq = 1)               AS new_customer_orders,
    COUNT(*) FILTER (WHERE customer_order_seq >= 2)              AS repeat_customer_orders,
    ROUND(
        COUNT(*) FILTER (WHERE customer_order_seq >= 2) * 100.0 / NULLIF(COUNT(*), 0),
        2
    )                                                            AS repeat_order_share_pct
FROM ranked_orders
WHERE purchase_year_month BETWEEN '2017-01' AND '2018-08'
GROUP BY purchase_year_month
ORDER BY purchase_year_month;

-- Q08: Purchase Frequency Distribution (Delivered Orders per Unique Customer)
SELECT
    CASE
        WHEN delivered_orders = 1 THEN '1 order'
        WHEN delivered_orders = 2 THEN '2 orders'
        WHEN delivered_orders = 3 THEN '3 orders'
        WHEN delivered_orders BETWEEN 4 AND 5 THEN '4-5 orders'
        ELSE '6+ orders'
    END                                                          AS order_frequency_bucket,
    COUNT(*)                                                     AS customer_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2)           AS customer_share_pct,
    SUM(total_merchandise_spend)                                 AS total_merchandise_revenue,
    ROUND(SUM(total_merchandise_spend) * 100.0 / SUM(SUM(total_merchandise_spend)) OVER (), 2)
                                                                 AS revenue_share_pct
FROM analytics.vw_customer_metrics
WHERE delivered_orders > 0
GROUP BY 1
ORDER BY MIN(delivered_orders);

-- Q09: Cohort Retention Matrix (Months 0 through 6, Core Window Cohorts)
SELECT
    cohort_year_month,
    MAX(cohort_size)                                             AS cohort_size,
    MAX(CASE WHEN month_number = 0 THEN retention_rate_pct END)  AS m0_pct,
    MAX(CASE WHEN month_number = 1 THEN retention_rate_pct END)  AS m1_pct,
    MAX(CASE WHEN month_number = 2 THEN retention_rate_pct END)  AS m2_pct,
    MAX(CASE WHEN month_number = 3 THEN retention_rate_pct END)  AS m3_pct,
    MAX(CASE WHEN month_number = 4 THEN retention_rate_pct END)  AS m4_pct,
    MAX(CASE WHEN month_number = 5 THEN retention_rate_pct END)  AS m5_pct,
    MAX(CASE WHEN month_number = 6 THEN retention_rate_pct END)  AS m6_pct
FROM analytics.vw_customer_retention
WHERE cohort_year_month <= '2018-02'   -- at least 6 months of observable window
GROUP BY cohort_year_month
ORDER BY cohort_year_month;

-- Q10: Practical Customer Value Segmentation (Frequency-Aware, Not Broken Quintiles)
WITH base AS (
    SELECT
        customer_unique_id,
        delivered_orders,
        total_merchandise_spend,
        is_true_multiday_repeat,
        (DATE '2018-08-31' - last_delivered_order_ts::DATE) AS recency_days
    FROM analytics.vw_customer_metrics
    WHERE delivered_orders > 0
      AND last_delivered_order_ts::DATE <= DATE '2018-08-31'
)
SELECT
    CASE
        WHEN delivered_orders >= 2 AND is_true_multiday_repeat AND total_merchandise_spend >= 300
            THEN 'Loyal High-Value Repeat'
        WHEN delivered_orders >= 2 AND is_true_multiday_repeat
            THEN 'Standard Multi-Day Repeat'
        WHEN delivered_orders >= 2
            THEN 'Sub-24h Split-Order Repeat'
        WHEN delivered_orders = 1 AND total_merchandise_spend >= 250
            THEN 'One-Time High-Value'
        WHEN delivered_orders = 1 AND recency_days <= 90
            THEN 'One-Time Recent (<=90d)'
        ELSE 'One-Time Older / Low-Spend'
    END                                                          AS customer_segment,
    COUNT(*)                                                     AS customers,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2)           AS customer_pct,
    SUM(total_merchandise_spend)                                 AS segment_revenue,
    ROUND(SUM(total_merchandise_spend) * 100.0 / SUM(SUM(total_merchandise_spend)) OVER (), 2)
                                                                 AS revenue_pct,
    ROUND(AVG(total_merchandise_spend), 2)                       AS avg_spend
FROM base
GROUP BY 1
ORDER BY segment_revenue DESC;

-- =============================================================================
-- SECTION C: DELIVERY AND OPERATIONS
-- =============================================================================

-- Q11: Overall Delivery SLA Performance (Delivered w/ Valid Timestamps, Core Window)
SELECT
    COUNT(*)                                                     AS evaluated_orders,
    ROUND(AVG(actual_delivery_days), 2)                          AS avg_actual_delivery_days,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY actual_delivery_days)::NUMERIC, 2)
                                                                 AS median_actual_delivery_days,
    ROUND(AVG(estimated_delivery_days), 2)                       AS avg_estimated_delivery_days,
    ROUND(AVG(delivery_delay_days), 2)                           AS avg_delay_days,
    COUNT(*) FILTER (WHERE delivery_status = 'On Time')          AS on_time_orders,
    COUNT(*) FILTER (WHERE delivery_status = 'Late')             AS late_orders,
    ROUND(COUNT(*) FILTER (WHERE delivery_status = 'On Time') * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                 AS on_time_pct,
    ROUND(COUNT(*) FILTER (WHERE delivery_status = 'Late') * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                 AS late_pct
FROM analytics.vw_delivery_performance
WHERE is_core_window = TRUE;

-- Q12: Monthly Delivery Performance Trend (Core Window)
SELECT
    purchase_year_month,
    COUNT(*)                                                     AS evaluated_orders,
    ROUND(AVG(actual_delivery_days), 2)                          AS avg_delivery_days,
    ROUND(COUNT(*) FILTER (WHERE delivery_status = 'Late') * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                 AS late_delivery_pct,
    ROUND(AVG(avg_review_score), 2)                              AS avg_review_score
FROM analytics.vw_delivery_performance
WHERE is_core_window = TRUE
GROUP BY purchase_year_month
ORDER BY purchase_year_month;

-- Q13: Delivery Performance by Customer State (States with >= 200 Orders)
SELECT
    customer_state,
    COUNT(*)                                                     AS evaluated_orders,
    ROUND(AVG(actual_delivery_days), 2)                          AS avg_delivery_days,
    ROUND(AVG(delivery_delay_days), 2)                           AS avg_delay_days,
    ROUND(COUNT(*) FILTER (WHERE delivery_status = 'On Time') * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                 AS on_time_pct,
    ROUND(COUNT(*) FILTER (WHERE delivery_status = 'Late') * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                 AS late_pct,
    ROUND(AVG(avg_review_score), 2)                              AS avg_review_score
FROM analytics.vw_delivery_performance
WHERE is_core_window = TRUE
GROUP BY customer_state
HAVING COUNT(*) >= 200
ORDER BY late_pct DESC;

-- Q14: Same-State vs. Interstate Delivery Performance
SELECT
    CASE
        WHEN is_same_state_delivery THEN 'Same-State (Intra-state)'
        ELSE 'Interstate (Cross-state)'
    END                                                          AS route_type,
    COUNT(*)                                                     AS evaluated_orders,
    ROUND(AVG(actual_delivery_days), 2)                          AS avg_delivery_days,
    ROUND(COUNT(*) FILTER (WHERE delivery_status = 'Late') * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                 AS late_pct,
    ROUND(AVG(avg_review_score), 2)                              AS avg_review_score
FROM analytics.vw_delivery_performance
WHERE is_core_window = TRUE
  AND is_same_state_delivery IS NOT NULL
GROUP BY 1
ORDER BY evaluated_orders DESC;

-- Q15: Worst & Best Delivery Performance by Product Category (>= 200 Orders)
SELECT
    product_category_display,
    distinct_orders,
    items_sold,
    merchandise_revenue,
    late_delivery_pct,
    avg_order_review_score,
    RANK() OVER (ORDER BY late_delivery_pct DESC)                AS worst_late_rank
FROM analytics.vw_category_performance
WHERE distinct_orders >= 200
ORDER BY late_delivery_pct DESC
LIMIT 15;

-- =============================================================================
-- SECTION D: PRODUCT AND SELLER PERFORMANCE
-- =============================================================================

-- Q16: Top 15 Product Categories by Merchandise Revenue & Share
SELECT
    RANK() OVER (ORDER BY merchandise_revenue DESC)              AS rev_rank,
    product_category_display,
    items_sold,
    distinct_orders,
    merchandise_revenue,
    freight_revenue,
    avg_item_price,
    revenue_share_pct,
    ROUND(SUM(revenue_share_pct) OVER (ORDER BY merchandise_revenue DESC), 2) AS cumulative_share_pct
FROM analytics.vw_category_performance
ORDER BY merchandise_revenue DESC
LIMIT 15;

-- Q17: Bottom 15 Product Categories by Merchandise Revenue (Low-Performing)
SELECT
    product_category_display,
    items_sold,
    distinct_orders,
    merchandise_revenue,
    revenue_share_pct,
    avg_order_review_score
FROM analytics.vw_category_performance
ORDER BY merchandise_revenue ASC
LIMIT 15;

-- Q18: Revenue Concentration (Pareto) Across Sellers
WITH seller_ranked AS (
    SELECT
        seller_id,
        seller_state,
        delivered_orders,
        merchandise_revenue,
        ROW_NUMBER() OVER (ORDER BY merchandise_revenue DESC, seller_id) AS seller_rank,
        COUNT(*) OVER ()                                                 AS total_active_sellers,
        SUM(merchandise_revenue) OVER ()                                 AS total_merch_revenue
    FROM analytics.vw_seller_performance
    WHERE delivered_orders > 0
)
SELECT
    CASE
        WHEN seller_rank <= CEIL(total_active_sellers * 0.01) THEN 'Top 1% Sellers'
        WHEN seller_rank <= CEIL(total_active_sellers * 0.05) THEN 'Top 1%-5% Sellers'
        WHEN seller_rank <= CEIL(total_active_sellers * 0.10) THEN 'Top 5%-10% Sellers'
        WHEN seller_rank <= CEIL(total_active_sellers * 0.20) THEN 'Top 10%-20% Sellers'
        ELSE 'Bottom 80% Sellers'
    END                                                          AS seller_tier,
    COUNT(*)                                                     AS seller_count,
    SUM(delivered_orders)                                        AS delivered_orders,
    SUM(merchandise_revenue)                                     AS tier_merchandise_revenue,
    ROUND(SUM(merchandise_revenue) * 100.0 / MAX(total_merch_revenue), 2) AS revenue_share_pct
FROM seller_ranked
GROUP BY 1
ORDER BY MIN(seller_rank);

-- Q19: Top 10 Sellers by Merchandise Revenue (with Dispatch SLA & Review)
SELECT
    RANK() OVER (ORDER BY merchandise_revenue DESC)              AS seller_rank,
    seller_id,
    seller_city,
    seller_state,
    delivered_orders,
    delivered_items_sold,
    merchandise_revenue,
    late_dispatch_pct,
    late_delivery_pct,
    avg_order_review_score
FROM analytics.vw_seller_performance
WHERE delivered_orders > 0
ORDER BY merchandise_revenue DESC
LIMIT 10;

-- Q20: Payment Method Mix & Installment Profile (All Delivered Orders)
SELECT
    p.payment_type,
    COUNT(*)                                                     AS payment_transactions,
    COUNT(DISTINCT p.order_id)                                   AS distinct_orders,
    SUM(p.payment_value)                                         AS total_payment_value,
    ROUND(SUM(p.payment_value) * 100.0 / SUM(SUM(p.payment_value)) OVER (), 2)
                                                                 AS payment_value_share_pct,
    ROUND(AVG(p.payment_value), 2)                               AS avg_transaction_value,
    ROUND(AVG(p.payment_installments), 2)                        AS avg_installments
FROM warehouse.fact_payments p
JOIN warehouse.fact_orders o
    ON p.order_id = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY p.payment_type
ORDER BY total_payment_value DESC;

-- =============================================================================
-- SECTION E: CUSTOMER SATISFACTION
-- =============================================================================

-- Q21: Overall Review Score Distribution (Delivered Orders, All History vs. Core)
SELECT
    review_score,
    COUNT(*)                                                     AS review_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2)           AS review_share_pct,
    COUNT(*) FILTER (WHERE has_comment_message)                  AS with_comment_count
FROM analytics.vw_review_performance
WHERE order_status = 'delivered' AND is_core_window = TRUE
GROUP BY review_score
ORDER BY review_score;

-- Q22: Review Score by Order Status (All Statuses)
SELECT
    order_status,
    COUNT(*)                                                     AS review_count,
    ROUND(AVG(review_score), 2)                                  AS avg_review_score,
    ROUND(COUNT(*) FILTER (WHERE review_score <= 2) * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                 AS pct_1_2_star,
    ROUND(COUNT(*) FILTER (WHERE review_score = 5) * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                 AS pct_5_star
FROM analytics.vw_review_performance
GROUP BY order_status
ORDER BY review_count DESC;

-- Q23: Review Scores by Delivery Status (Delivered Orders, Core Window)
SELECT
    delivery_status,
    COUNT(*)                                                     AS review_count,
    ROUND(AVG(review_score), 2)                                  AS avg_review_score,
    ROUND(COUNT(*) FILTER (WHERE review_score <= 2) * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                 AS pct_negative_1_2_star,
    ROUND(COUNT(*) FILTER (WHERE review_score = 5) * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                 AS pct_5_star
FROM analytics.vw_review_performance
WHERE order_status = 'delivered'
  AND is_core_window = TRUE
  AND delivery_status IN ('On Time', 'Late')
GROUP BY delivery_status
ORDER BY avg_review_score DESC;

-- Q24: Relationship Between Delivery Delay Bucket & Review Score
--      (Sensitivity check: includes separate avg excluding pre-delivery reviews!)
SELECT
    delivery_delay_bucket,
    COUNT(*)                                                     AS review_count,
    ROUND(AVG(review_score), 2)                                  AS avg_review_score_all,
    ROUND(AVG(review_score) FILTER (WHERE NOT is_review_before_delivery), 2)
                                                                 AS avg_review_score_post_delivery,
    ROUND(COUNT(*) FILTER (WHERE review_score <= 2) * 100.0 / NULLIF(COUNT(*), 0), 2)
                                                                 AS pct_1_2_star
FROM analytics.vw_review_performance
WHERE order_status = 'delivered'
  AND is_core_window = TRUE
  AND delivery_status IN ('On Time', 'Late')
GROUP BY delivery_delay_bucket
ORDER BY
    CASE delivery_delay_bucket
        WHEN 'Early (7+ days)' THEN 1
        WHEN 'Early (1-6 days)'  THEN 2
        WHEN 'Exact Due Date'    THEN 3
        WHEN 'Late (1-3 days)'   THEN 4
        WHEN 'Late (4-7 days)'   THEN 5
        WHEN 'Late (8-14 days)'  THEN 6
        WHEN 'Late (15+ days)'   THEN 7
        ELSE 99
    END;
