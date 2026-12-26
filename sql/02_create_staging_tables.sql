-- =============================================================================
-- 02_create_staging_tables.sql
-- Purpose: Create staging tables matching the exact headers & data types
--          of all 9 cleaned CSV files in data/processed/.
-- Note:    ZIP code prefixes are stored as CHAR(5) to preserve leading zeros.
-- =============================================================================

-- Drop in safe order for reproducible reloads
DROP TABLE IF EXISTS staging.order_reviews CASCADE;
DROP TABLE IF EXISTS staging.order_payments CASCADE;
DROP TABLE IF EXISTS staging.order_items CASCADE;
DROP TABLE IF EXISTS staging.orders CASCADE;
DROP TABLE IF EXISTS staging.products CASCADE;
DROP TABLE IF EXISTS staging.sellers CASCADE;
DROP TABLE IF EXISTS staging.customers CASCADE;
DROP TABLE IF EXISTS staging.geolocation CASCADE;
DROP TABLE IF EXISTS staging.product_category_name_translation CASCADE;

-- 1. customers_clean.csv (99,441 rows)
CREATE TABLE staging.customers (
    customer_id               VARCHAR(32) NOT NULL,
    customer_unique_id        VARCHAR(32) NOT NULL,
    customer_zip_code_prefix  CHAR(5)     NOT NULL,
    customer_city             VARCHAR(64) NOT NULL,
    customer_state            CHAR(2)     NOT NULL
);

-- 2. geolocation_clean.csv (19,011 rows - 1 row per valid ZIP prefix)
CREATE TABLE staging.geolocation (
    geolocation_zip_code_prefix  CHAR(5)        NOT NULL,
    geolocation_lat              NUMERIC(10, 6) NOT NULL,
    geolocation_lng              NUMERIC(10, 6) NOT NULL,
    geolocation_city             VARCHAR(64)    NOT NULL,
    geolocation_state            CHAR(2)        NOT NULL,
    sample_point_count           INTEGER        NOT NULL,
    distinct_state_count         SMALLINT       NOT NULL,
    distinct_city_count          SMALLINT       NOT NULL,
    had_multiple_states          BOOLEAN        NOT NULL,
    had_multiple_city_names      BOOLEAN        NOT NULL
);

-- 3. orders_clean.csv (99,441 rows)
CREATE TABLE staging.orders (
    order_id                           VARCHAR(32) NOT NULL,
    customer_id                        VARCHAR(32) NOT NULL,
    order_status                       VARCHAR(20) NOT NULL,
    order_purchase_timestamp           TIMESTAMP   NOT NULL,
    order_approved_at                  TIMESTAMP,
    order_delivered_carrier_date       TIMESTAMP,
    order_delivered_customer_date      TIMESTAMP,
    order_estimated_delivery_date      TIMESTAMP   NOT NULL,
    is_delivered_missing_date          BOOLEAN     NOT NULL,
    is_delivered_missing_carrier_date  BOOLEAN     NOT NULL,
    is_delivered_missing_approved_at   BOOLEAN     NOT NULL,
    is_canceled_with_delivery_date     BOOLEAN     NOT NULL,
    is_carrier_before_purchase         BOOLEAN     NOT NULL,
    is_carrier_before_approved         BOOLEAN     NOT NULL,
    is_delivered_before_carrier        BOOLEAN     NOT NULL,
    has_lifecycle_anomaly              BOOLEAN     NOT NULL,
    is_core_window                     BOOLEAN     NOT NULL
);

-- 4. order_items_clean.csv (112,650 rows)
CREATE TABLE staging.order_items (
    order_id                   VARCHAR(32)    NOT NULL,
    order_item_id              SMALLINT       NOT NULL,
    product_id                 VARCHAR(32)    NOT NULL,
    seller_id                  VARCHAR(32)    NOT NULL,
    shipping_limit_date        TIMESTAMP      NOT NULL,
    price                      NUMERIC(12, 2) NOT NULL,
    freight_value              NUMERIC(12, 2) NOT NULL,
    is_shipping_limit_outlier  BOOLEAN        NOT NULL,
    is_zero_freight            BOOLEAN        NOT NULL
);

-- 5. order_payments_clean.csv (103,886 rows)
CREATE TABLE staging.order_payments (
    order_id                   VARCHAR(32)    NOT NULL,
    payment_sequential         SMALLINT       NOT NULL,
    payment_type               VARCHAR(20)    NOT NULL,
    payment_installments       SMALLINT       NOT NULL,
    payment_value              NUMERIC(12, 2) NOT NULL,
    is_payment_type_undefined  BOOLEAN        NOT NULL,
    is_zero_payment_value      BOOLEAN        NOT NULL,
    is_invalid_installments    BOOLEAN        NOT NULL
);

-- 6. order_reviews_clean.csv (99,224 rows)
CREATE TABLE staging.order_reviews (
    review_id                  VARCHAR(32) NOT NULL,
    order_id                   VARCHAR(32) NOT NULL,
    review_score               SMALLINT    NOT NULL,
    review_comment_title       TEXT,
    review_comment_message     TEXT,
    review_creation_date       TIMESTAMP   NOT NULL,
    review_answer_timestamp    TIMESTAMP   NOT NULL,
    has_comment_title          BOOLEAN     NOT NULL,
    has_comment_message        BOOLEAN     NOT NULL,
    is_shared_review_id        BOOLEAN     NOT NULL,
    is_multi_review_order      BOOLEAN     NOT NULL,
    is_review_before_purchase  BOOLEAN     NOT NULL,
    is_review_before_delivery  BOOLEAN     NOT NULL
);

-- 7. products_clean.csv (32,951 rows)
CREATE TABLE staging.products (
    product_id                  VARCHAR(32) NOT NULL,
    product_category_name       VARCHAR(64) NOT NULL,
    product_name_length         INTEGER,
    product_description_length  INTEGER,
    product_photos_qty          INTEGER,
    product_weight_g            INTEGER,
    product_length_cm           INTEGER,
    product_height_cm           INTEGER,
    product_width_cm            INTEGER,
    is_category_missing         BOOLEAN     NOT NULL,
    is_category_untranslated    BOOLEAN     NOT NULL,
    is_weight_zero              BOOLEAN     NOT NULL,
    is_dimensions_missing       BOOLEAN     NOT NULL
);

-- 8. sellers_clean.csv (3,095 rows)
CREATE TABLE staging.sellers (
    seller_id                          VARCHAR(32) NOT NULL,
    seller_zip_code_prefix             CHAR(5)     NOT NULL,
    seller_city                        VARCHAR(64) NOT NULL,
    seller_state                       CHAR(2)     NOT NULL,
    seller_city_raw                    VARCHAR(64) NOT NULL,
    is_seller_city_cleaned_or_suspect  BOOLEAN     NOT NULL,
    is_seller_city_unknown             BOOLEAN     NOT NULL
);

-- 9. product_category_name_translation_clean.csv (71 rows)
CREATE TABLE staging.product_category_name_translation (
    product_category_name          VARCHAR(64) NOT NULL,
    product_category_name_english  VARCHAR(64) NOT NULL
);
