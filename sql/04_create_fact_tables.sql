-- =============================================================================
-- 04_create_fact_tables.sql
-- Purpose: Create and populate star-schema fact tables in `warehouse`.
--   - fact_orders      : 1 row per order (99,441 rows)
--   - fact_order_items : 1 row per order line item (112,650 rows)
--   - fact_payments    : 1 row per payment transaction (103,886 rows)
--   - fact_reviews     : 1 row per review-order link (99,224 rows)
-- =============================================================================

DROP TABLE IF EXISTS warehouse.fact_reviews CASCADE;
DROP TABLE IF EXISTS warehouse.fact_payments CASCADE;
DROP TABLE IF EXISTS warehouse.fact_order_items CASCADE;
DROP TABLE IF EXISTS warehouse.fact_orders CASCADE;

-- -----------------------------------------------------------------------------
-- 1. fact_orders | Grain: 1 row per order_id
-- -----------------------------------------------------------------------------
CREATE TABLE warehouse.fact_orders (
    order_id                           VARCHAR(32) PRIMARY KEY,
    customer_id                        VARCHAR(32) NOT NULL REFERENCES warehouse.dim_customer(customer_id),
    purchase_date_key                  INTEGER     NOT NULL REFERENCES warehouse.dim_date(date_key),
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

INSERT INTO warehouse.fact_orders
SELECT
    o.order_id,
    o.customer_id,
    TO_CHAR(o.order_purchase_timestamp::DATE, 'YYYYMMDD')::INTEGER AS purchase_date_key,
    o.order_status,
    o.order_purchase_timestamp,
    o.order_approved_at,
    o.order_delivered_carrier_date,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    o.is_delivered_missing_date,
    o.is_delivered_missing_carrier_date,
    o.is_delivered_missing_approved_at,
    o.is_canceled_with_delivery_date,
    o.is_carrier_before_purchase,
    o.is_carrier_before_approved,
    o.is_delivered_before_carrier,
    o.has_lifecycle_anomaly,
    o.is_core_window
FROM staging.orders o;

CREATE INDEX idx_fact_orders_customer    ON warehouse.fact_orders (customer_id);
CREATE INDEX idx_fact_orders_date_key    ON warehouse.fact_orders (purchase_date_key);
CREATE INDEX idx_fact_orders_status      ON warehouse.fact_orders (order_status);
CREATE INDEX idx_fact_orders_core_window ON warehouse.fact_orders (is_core_window);
CREATE INDEX idx_fact_orders_purchase_ts ON warehouse.fact_orders (order_purchase_timestamp);

-- -----------------------------------------------------------------------------
-- 2. fact_order_items | Grain: 1 row per (order_id, order_item_id)
-- -----------------------------------------------------------------------------
CREATE TABLE warehouse.fact_order_items (
    order_id                   VARCHAR(32)    NOT NULL REFERENCES warehouse.fact_orders(order_id),
    order_item_id              SMALLINT       NOT NULL,
    product_id                 VARCHAR(32)    NOT NULL REFERENCES warehouse.dim_product(product_id),
    seller_id                  VARCHAR(32)    NOT NULL REFERENCES warehouse.dim_seller(seller_id),
    shipping_limit_date        TIMESTAMP      NOT NULL,
    price                      NUMERIC(12, 2) NOT NULL CHECK (price >= 0),
    freight_value              NUMERIC(12, 2) NOT NULL CHECK (freight_value >= 0),
    item_total_value           NUMERIC(12, 2) NOT NULL,
    is_shipping_limit_outlier  BOOLEAN        NOT NULL,
    is_zero_freight            BOOLEAN        NOT NULL,
    PRIMARY KEY (order_id, order_item_id)
);

INSERT INTO warehouse.fact_order_items
SELECT
    order_id,
    order_item_id,
    product_id,
    seller_id,
    shipping_limit_date,
    price,
    freight_value,
    (price + freight_value) AS item_total_value,
    is_shipping_limit_outlier,
    is_zero_freight
FROM staging.order_items;

CREATE INDEX idx_fact_order_items_product ON warehouse.fact_order_items (product_id);
CREATE INDEX idx_fact_order_items_seller  ON warehouse.fact_order_items (seller_id);

-- -----------------------------------------------------------------------------
-- 3. fact_payments | Grain: 1 row per (order_id, payment_sequential)
-- -----------------------------------------------------------------------------
CREATE TABLE warehouse.fact_payments (
    order_id                   VARCHAR(32)    NOT NULL REFERENCES warehouse.fact_orders(order_id),
    payment_sequential         SMALLINT       NOT NULL,
    payment_type               VARCHAR(20)    NOT NULL,
    payment_installments       SMALLINT       NOT NULL CHECK (payment_installments >= 0),
    payment_value              NUMERIC(12, 2) NOT NULL CHECK (payment_value >= 0),
    is_payment_type_undefined  BOOLEAN        NOT NULL,
    is_zero_payment_value      BOOLEAN        NOT NULL,
    is_invalid_installments    BOOLEAN        NOT NULL,
    PRIMARY KEY (order_id, payment_sequential)
);

INSERT INTO warehouse.fact_payments
SELECT
    order_id,
    payment_sequential,
    payment_type,
    payment_installments,
    payment_value,
    is_payment_type_undefined,
    is_zero_payment_value,
    is_invalid_installments
FROM staging.order_payments;

CREATE INDEX idx_fact_payments_type ON warehouse.fact_payments (payment_type);

-- -----------------------------------------------------------------------------
-- 4. fact_reviews | Grain: 1 row per (review_id, order_id)
--    NOTE: Neither review_id nor order_id is unique alone (composite PK required).
-- -----------------------------------------------------------------------------
CREATE TABLE warehouse.fact_reviews (
    review_id                  VARCHAR(32) NOT NULL,
    order_id                   VARCHAR(32) NOT NULL REFERENCES warehouse.fact_orders(order_id),
    review_score               SMALLINT    NOT NULL CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title       TEXT,
    review_comment_message     TEXT,
    review_creation_date       TIMESTAMP   NOT NULL,
    review_answer_timestamp    TIMESTAMP   NOT NULL,
    has_comment_title          BOOLEAN     NOT NULL,
    has_comment_message        BOOLEAN     NOT NULL,
    is_shared_review_id        BOOLEAN     NOT NULL,
    is_multi_review_order      BOOLEAN     NOT NULL,
    is_review_before_purchase  BOOLEAN     NOT NULL,
    is_review_before_delivery  BOOLEAN     NOT NULL,
    PRIMARY KEY (review_id, order_id)
);

INSERT INTO warehouse.fact_reviews
SELECT
    review_id,
    order_id,
    review_score,
    review_comment_title,
    review_comment_message,
    review_creation_date,
    review_answer_timestamp,
    has_comment_title,
    has_comment_message,
    is_shared_review_id,
    is_multi_review_order,
    is_review_before_purchase,
    is_review_before_delivery
FROM staging.order_reviews;

CREATE INDEX idx_fact_reviews_order_id ON warehouse.fact_reviews (order_id);
CREATE INDEX idx_fact_reviews_score    ON warehouse.fact_reviews (review_score);

-- Refresh PostgreSQL planner statistics immediately after bulk load
-- (prevents slow nested-loop plans when querying analytical views)
ANALYZE warehouse.dim_geography;
ANALYZE warehouse.dim_customer;
ANALYZE warehouse.dim_product;
ANALYZE warehouse.dim_seller;
ANALYZE warehouse.dim_date;
ANALYZE warehouse.fact_orders;
ANALYZE warehouse.fact_order_items;
ANALYZE warehouse.fact_payments;
ANALYZE warehouse.fact_reviews;
