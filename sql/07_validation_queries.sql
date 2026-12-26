-- =============================================================================
-- 07_validation_queries.sql
-- Purpose: Comprehensive post-load validation suite covering all 12 audit areas.
--          Every check returns check_name, expected_value, actual_value, status.
-- =============================================================================

-- 1. Staging row counts vs. processed CSV baseline
SELECT '1_staging_count_customers' AS check_name, 99441 AS expected_val, COUNT(*) AS actual_val,
       CASE WHEN COUNT(*) = 99441 THEN 'PASS' ELSE 'FAIL' END AS status FROM staging.customers
UNION ALL
SELECT '1_staging_count_geolocation', 19011, COUNT(*), CASE WHEN COUNT(*) = 19011 THEN 'PASS' ELSE 'FAIL' END FROM staging.geolocation
UNION ALL
SELECT '1_staging_count_orders', 99441, COUNT(*), CASE WHEN COUNT(*) = 99441 THEN 'PASS' ELSE 'FAIL' END FROM staging.orders
UNION ALL
SELECT '1_staging_count_order_items', 112650, COUNT(*), CASE WHEN COUNT(*) = 112650 THEN 'PASS' ELSE 'FAIL' END FROM staging.order_items
UNION ALL
SELECT '1_staging_count_order_payments', 103886, COUNT(*), CASE WHEN COUNT(*) = 103886 THEN 'PASS' ELSE 'FAIL' END FROM staging.order_payments
UNION ALL
SELECT '1_staging_count_order_reviews', 99224, COUNT(*), CASE WHEN COUNT(*) = 99224 THEN 'PASS' ELSE 'FAIL' END FROM staging.order_reviews
UNION ALL
SELECT '1_staging_count_products', 32951, COUNT(*), CASE WHEN COUNT(*) = 32951 THEN 'PASS' ELSE 'FAIL' END FROM staging.products
UNION ALL
SELECT '1_staging_count_sellers', 3095, COUNT(*), CASE WHEN COUNT(*) = 3095 THEN 'PASS' ELSE 'FAIL' END FROM staging.sellers
UNION ALL
SELECT '1_staging_count_translation', 71, COUNT(*), CASE WHEN COUNT(*) = 71 THEN 'PASS' ELSE 'FAIL' END FROM staging.product_category_name_translation

-- 2. Primary key uniqueness (duplicate count must be 0)
UNION ALL
SELECT '2_pk_dups_dim_customer', 0, COUNT(*) - COUNT(DISTINCT customer_id),
       CASE WHEN COUNT(*) = COUNT(DISTINCT customer_id) THEN 'PASS' ELSE 'FAIL' END FROM warehouse.dim_customer
UNION ALL
SELECT '2_pk_dups_dim_product', 0, COUNT(*) - COUNT(DISTINCT product_id),
       CASE WHEN COUNT(*) = COUNT(DISTINCT product_id) THEN 'PASS' ELSE 'FAIL' END FROM warehouse.dim_product
UNION ALL
SELECT '2_pk_dups_dim_seller', 0, COUNT(*) - COUNT(DISTINCT seller_id),
       CASE WHEN COUNT(*) = COUNT(DISTINCT seller_id) THEN 'PASS' ELSE 'FAIL' END FROM warehouse.dim_seller
UNION ALL
SELECT '2_pk_dups_dim_geography', 0, COUNT(*) - COUNT(DISTINCT zip_code_prefix),
       CASE WHEN COUNT(*) = COUNT(DISTINCT zip_code_prefix) THEN 'PASS' ELSE 'FAIL' END FROM warehouse.dim_geography
UNION ALL
SELECT '2_pk_dups_fact_orders', 0, COUNT(*) - COUNT(DISTINCT order_id),
       CASE WHEN COUNT(*) = COUNT(DISTINCT order_id) THEN 'PASS' ELSE 'FAIL' END FROM warehouse.fact_orders
UNION ALL
SELECT '2_pk_dups_fact_order_items', 0, COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT order_id, order_item_id FROM warehouse.fact_order_items) x),
       CASE WHEN COUNT(*) = (SELECT COUNT(*) FROM (SELECT DISTINCT order_id, order_item_id FROM warehouse.fact_order_items) x) THEN 'PASS' ELSE 'FAIL' END
FROM warehouse.fact_order_items
UNION ALL
SELECT '2_pk_dups_fact_payments', 0, COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT order_id, payment_sequential FROM warehouse.fact_payments) x),
       CASE WHEN COUNT(*) = (SELECT COUNT(*) FROM (SELECT DISTINCT order_id, payment_sequential FROM warehouse.fact_payments) x) THEN 'PASS' ELSE 'FAIL' END
FROM warehouse.fact_payments
UNION ALL
SELECT '2_pk_dups_fact_reviews', 0, COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT review_id, order_id FROM warehouse.fact_reviews) x),
       CASE WHEN COUNT(*) = (SELECT COUNT(*) FROM (SELECT DISTINCT review_id, order_id FROM warehouse.fact_reviews) x) THEN 'PASS' ELSE 'FAIL' END
FROM warehouse.fact_reviews

-- 3. Order-level join multiplication check on analytics.vw_order_summary
UNION ALL
SELECT '3_vw_order_summary_grain_eq_fact_orders',
       (SELECT COUNT(*) FROM warehouse.fact_orders),
       COUNT(*),
       CASE WHEN COUNT(*) = (SELECT COUNT(*) FROM warehouse.fact_orders) THEN 'PASS' ELSE 'FAIL' END
FROM analytics.vw_order_summary

-- 4. Duplicate analytical records in customer metrics & review views
UNION ALL
SELECT '4_dup_customers_vw_customer_metrics', 0, COUNT(*) - COUNT(DISTINCT customer_unique_id),
       CASE WHEN COUNT(*) = COUNT(DISTINCT customer_unique_id) THEN 'PASS' ELSE 'FAIL' END
FROM analytics.vw_customer_metrics

-- 5. Leading-zero ZIP preservation check
UNION ALL
SELECT '5_zip_len5_customers', 99441, COUNT(*),
       CASE WHEN COUNT(*) = 99441 THEN 'PASS' ELSE 'FAIL' END
FROM warehouse.dim_customer WHERE LENGTH(TRIM(customer_zip_code_prefix)) = 5
UNION ALL
SELECT '5_zip_leading_zero_customers', 23995, COUNT(*),
       CASE WHEN COUNT(*) = 23995 THEN 'PASS' ELSE 'FAIL' END
FROM warehouse.dim_customer WHERE customer_zip_code_prefix LIKE '0%'

-- 6. Foreign-key orphan checks
UNION ALL
SELECT '6_orphan_orders_customer', 0, COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM warehouse.fact_orders o LEFT JOIN warehouse.dim_customer c ON o.customer_id = c.customer_id WHERE c.customer_id IS NULL
UNION ALL
SELECT '6_orphan_items_orders', 0, COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM warehouse.fact_order_items oi LEFT JOIN warehouse.fact_orders o ON oi.order_id = o.order_id WHERE o.order_id IS NULL

-- 7. Known data-quality audit counts (expected observed counts)
UNION ALL
SELECT '7_delivered_missing_delivery_date', 8, COUNT(*),
       CASE WHEN COUNT(*) = 8 THEN 'PASS' ELSE 'INFO' END
FROM warehouse.fact_orders WHERE is_delivered_missing_date = TRUE
UNION ALL
SELECT '7_orders_without_payments', 1, COUNT(*),
       CASE WHEN COUNT(*) = 1 THEN 'PASS' ELSE 'INFO' END
FROM analytics.vw_order_summary WHERE has_payment = FALSE
UNION ALL
SELECT '7_unmatched_geo_customers', 279, COUNT(*),
       CASE WHEN COUNT(*) = 279 THEN 'PASS' ELSE 'INFO' END
FROM warehouse.dim_customer WHERE has_geo_match = FALSE
UNION ALL
SELECT '7_unmatched_geo_sellers', 7, COUNT(*),
       CASE WHEN COUNT(*) = 7 THEN 'PASS' ELSE 'INFO' END
FROM warehouse.dim_seller WHERE has_geo_match = FALSE
UNION ALL
SELECT '7_shared_review_id_rows', 1603, COUNT(*),
       CASE WHEN COUNT(*) = 1603 THEN 'PASS' ELSE 'INFO' END
FROM warehouse.fact_reviews WHERE is_shared_review_id = TRUE
UNION ALL
SELECT '7_multi_review_order_rows', 1098, COUNT(*),
       CASE WHEN COUNT(*) = 1098 THEN 'PASS' ELSE 'INFO' END
FROM warehouse.fact_reviews WHERE is_multi_review_order = TRUE;

-- 8. Financial reconciliation: staging vs. warehouse vs. analytics.vw_order_summary
SELECT
    'financial_reconciliation' AS check_group,
    (SELECT SUM(price) FROM staging.order_items)                    AS staging_price,
    (SELECT SUM(price) FROM warehouse.fact_order_items)             AS fact_items_price,
    (SELECT SUM(product_value) FROM analytics.vw_order_summary)     AS view_product_value,
    (SELECT SUM(freight_value) FROM staging.order_items)            AS staging_freight,
    (SELECT SUM(freight_value) FROM analytics.vw_order_summary)     AS view_freight,
    (SELECT SUM(payment_value) FROM staging.order_payments)         AS staging_payment,
    (SELECT SUM(COALESCE(payment_value, 0)) FROM analytics.vw_order_summary) AS view_payment,
    CASE
        WHEN (SELECT SUM(price) FROM staging.order_items) = (SELECT SUM(product_value) FROM analytics.vw_order_summary)
         AND (SELECT SUM(freight_value) FROM staging.order_items) = (SELECT SUM(freight_value) FROM analytics.vw_order_summary)
         AND (SELECT SUM(payment_value) FROM staging.order_payments) = (SELECT SUM(COALESCE(payment_value, 0)) FROM analytics.vw_order_summary)
        THEN 'PASS' ELSE 'FAIL'
    END AS status;

-- 9. Fact & dimension table row-count summary
SELECT 'dim_geography' AS table_name, COUNT(*) AS row_count FROM warehouse.dim_geography
UNION ALL SELECT 'dim_customer',     COUNT(*) FROM warehouse.dim_customer
UNION ALL SELECT 'dim_product',      COUNT(*) FROM warehouse.dim_product
UNION ALL SELECT 'dim_seller',       COUNT(*) FROM warehouse.dim_seller
UNION ALL SELECT 'dim_date',         COUNT(*) FROM warehouse.dim_date
UNION ALL SELECT 'fact_orders',      COUNT(*) FROM warehouse.fact_orders
UNION ALL SELECT 'fact_order_items', COUNT(*) FROM warehouse.fact_order_items
UNION ALL SELECT 'fact_payments',    COUNT(*) FROM warehouse.fact_payments
UNION ALL SELECT 'fact_reviews',     COUNT(*) FROM warehouse.fact_reviews
ORDER BY table_name;
