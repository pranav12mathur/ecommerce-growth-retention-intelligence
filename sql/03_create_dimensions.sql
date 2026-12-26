-- =============================================================================
-- 03_create_dimensions.sql
-- Purpose: Create and populate star-schema dimension tables in `warehouse`.
--   - dim_geography (1 row per valid 5-char ZIP code prefix)
--   - dim_customer  (1 row per order-scoped customer_id; carries customer_unique_id)
--   - dim_product   (1 row per product_id; left-joins authentic English translations)
--   - dim_seller    (1 row per seller_id)
--   - dim_date      (1 row per calendar date, 2016-09-01 through 2018-12-31)
-- =============================================================================

-- Drop existing fact tables first only if re-running dimensions standalone
DROP TABLE IF EXISTS warehouse.fact_reviews CASCADE;
DROP TABLE IF EXISTS warehouse.fact_payments CASCADE;
DROP TABLE IF EXISTS warehouse.fact_order_items CASCADE;
DROP TABLE IF EXISTS warehouse.fact_orders CASCADE;

DROP TABLE IF EXISTS warehouse.dim_date CASCADE;
DROP TABLE IF EXISTS warehouse.dim_seller CASCADE;
DROP TABLE IF EXISTS warehouse.dim_product CASCADE;
DROP TABLE IF EXISTS warehouse.dim_customer CASCADE;
DROP TABLE IF EXISTS warehouse.dim_geography CASCADE;

-- -----------------------------------------------------------------------------
-- 1. dim_geography | Grain: 1 row per valid 5-character Brazilian ZIP prefix
-- -----------------------------------------------------------------------------
CREATE TABLE warehouse.dim_geography (
    zip_code_prefix          CHAR(5)        PRIMARY KEY,
    latitude                 NUMERIC(10, 6) NOT NULL,
    longitude                NUMERIC(10, 6) NOT NULL,
    city                     VARCHAR(64)    NOT NULL,
    state                    CHAR(2)        NOT NULL,
    sample_point_count       INTEGER        NOT NULL,
    distinct_state_count     SMALLINT       NOT NULL,
    distinct_city_count      SMALLINT       NOT NULL,
    had_multiple_states      BOOLEAN        NOT NULL,
    had_multiple_city_names  BOOLEAN        NOT NULL
);

INSERT INTO warehouse.dim_geography
SELECT
    geolocation_zip_code_prefix,
    geolocation_lat,
    geolocation_lng,
    geolocation_city,
    geolocation_state,
    sample_point_count,
    distinct_state_count,
    distinct_city_count,
    had_multiple_states,
    had_multiple_city_names
FROM staging.geolocation;

-- -----------------------------------------------------------------------------
-- 2. dim_customer | Grain: 1 row per order-scoped customer_id
--    IMPORTANT: Use customer_unique_id for repeat-purchase & retention analysis.
--    Note: zip_code_prefix has NO hard FK to dim_geography because 279 valid
--    customer rows reference ZIP prefixes absent from geolocation_clean.csv.
-- -----------------------------------------------------------------------------
CREATE TABLE warehouse.dim_customer (
    customer_id               VARCHAR(32) PRIMARY KEY,
    customer_unique_id        VARCHAR(32) NOT NULL,
    customer_zip_code_prefix  CHAR(5)     NOT NULL,
    customer_city             VARCHAR(64) NOT NULL,
    customer_state            CHAR(2)     NOT NULL,
    has_geo_match             BOOLEAN     NOT NULL
);

INSERT INTO warehouse.dim_customer
SELECT
    c.customer_id,
    c.customer_unique_id,
    c.customer_zip_code_prefix,
    c.customer_city,
    c.customer_state,
    (g.zip_code_prefix IS NOT NULL) AS has_geo_match
FROM staging.customers c
LEFT JOIN warehouse.dim_geography g
    ON c.customer_zip_code_prefix = g.zip_code_prefix;

CREATE INDEX idx_dim_customer_unique_id ON warehouse.dim_customer (customer_unique_id);
CREATE INDEX idx_dim_customer_state     ON warehouse.dim_customer (customer_state);
CREATE INDEX idx_dim_customer_zip       ON warehouse.dim_customer (customer_zip_code_prefix);

-- -----------------------------------------------------------------------------
-- 3. dim_product | Grain: 1 row per product_id
--    Note: Does NOT fabricate English names for the 2 untranslated categories.
-- -----------------------------------------------------------------------------
CREATE TABLE warehouse.dim_product (
    product_id                     VARCHAR(32) PRIMARY KEY,
    product_category_name          VARCHAR(64) NOT NULL,
    product_category_name_english  VARCHAR(64),
    product_category_display       VARCHAR(64) NOT NULL,
    product_name_length            INTEGER,
    product_description_length     INTEGER,
    product_photos_qty             INTEGER,
    product_weight_g               INTEGER,
    product_length_cm              INTEGER,
    product_height_cm              INTEGER,
    product_width_cm               INTEGER,
    is_category_missing            BOOLEAN     NOT NULL,
    is_category_untranslated       BOOLEAN     NOT NULL,
    is_weight_zero                 BOOLEAN     NOT NULL,
    is_dimensions_missing          BOOLEAN     NOT NULL
);

INSERT INTO warehouse.dim_product
SELECT
    p.product_id,
    p.product_category_name,
    t.product_category_name_english,
    COALESCE(t.product_category_name_english, p.product_category_name) AS product_category_display,
    p.product_name_length,
    p.product_description_length,
    p.product_photos_qty,
    p.product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm,
    p.is_category_missing,
    p.is_category_untranslated,
    p.is_weight_zero,
    p.is_dimensions_missing
FROM staging.products p
LEFT JOIN staging.product_category_name_translation t
    ON p.product_category_name = t.product_category_name;

CREATE INDEX idx_dim_product_category ON warehouse.dim_product (product_category_display);

-- -----------------------------------------------------------------------------
-- 4. dim_seller | Grain: 1 row per seller_id
--    Note: 7 valid sellers reference ZIP prefixes absent from dim_geography.
-- -----------------------------------------------------------------------------
CREATE TABLE warehouse.dim_seller (
    seller_id                          VARCHAR(32) PRIMARY KEY,
    seller_zip_code_prefix             CHAR(5)     NOT NULL,
    seller_city                        VARCHAR(64) NOT NULL,
    seller_state                       CHAR(2)     NOT NULL,
    seller_city_raw                    VARCHAR(64) NOT NULL,
    is_seller_city_cleaned_or_suspect  BOOLEAN     NOT NULL,
    is_seller_city_unknown             BOOLEAN     NOT NULL,
    has_geo_match                      BOOLEAN     NOT NULL
);

INSERT INTO warehouse.dim_seller
SELECT
    s.seller_id,
    s.seller_zip_code_prefix,
    s.seller_city,
    s.seller_state,
    s.seller_city_raw,
    s.is_seller_city_cleaned_or_suspect,
    s.is_seller_city_unknown,
    (g.zip_code_prefix IS NOT NULL) AS has_geo_match
FROM staging.sellers s
LEFT JOIN warehouse.dim_geography g
    ON s.seller_zip_code_prefix = g.zip_code_prefix;

CREATE INDEX idx_dim_seller_state ON warehouse.dim_seller (seller_state);
CREATE INDEX idx_dim_seller_zip   ON warehouse.dim_seller (seller_zip_code_prefix);

-- -----------------------------------------------------------------------------
-- 5. dim_date | Grain: 1 row per calendar date (2016-09-01 to 2018-12-31)
-- -----------------------------------------------------------------------------
CREATE TABLE warehouse.dim_date (
    date_key         INTEGER     PRIMARY KEY,
    full_date        DATE        UNIQUE NOT NULL,
    year             SMALLINT    NOT NULL,
    quarter          SMALLINT    NOT NULL,
    month            SMALLINT    NOT NULL,
    month_name       VARCHAR(10) NOT NULL,
    year_month       CHAR(7)     NOT NULL,
    week_of_year     SMALLINT    NOT NULL,
    day_of_month     SMALLINT    NOT NULL,
    day_of_week_iso  SMALLINT    NOT NULL,
    day_name         VARCHAR(10) NOT NULL,
    is_weekend       BOOLEAN     NOT NULL,
    is_core_window   BOOLEAN     NOT NULL
);

INSERT INTO warehouse.dim_date
SELECT
    TO_CHAR(d, 'YYYYMMDD')::INTEGER                   AS date_key,
    d::DATE                                           AS full_date,
    EXTRACT(YEAR FROM d)::SMALLINT                    AS year,
    EXTRACT(QUARTER FROM d)::SMALLINT                 AS quarter,
    EXTRACT(MONTH FROM d)::SMALLINT                   AS month,
    TRIM(TO_CHAR(d, 'Month'))                         AS month_name,
    TO_CHAR(d, 'YYYY-MM')                             AS year_month,
    EXTRACT(WEEK FROM d)::SMALLINT                    AS week_of_year,
    EXTRACT(DAY FROM d)::SMALLINT                     AS day_of_month,
    EXTRACT(ISODOW FROM d)::SMALLINT                  AS day_of_week_iso,
    TRIM(TO_CHAR(d, 'Day'))                           AS day_name,
    EXTRACT(ISODOW FROM d) IN (6, 7)                  AS is_weekend,
    (d::DATE BETWEEN DATE '2017-01-01' AND DATE '2018-08-31') AS is_core_window
FROM generate_series(DATE '2016-09-01', DATE '2018-12-31', INTERVAL '1 day') AS gs(d);

CREATE INDEX idx_dim_date_year_month ON warehouse.dim_date (year_month);
