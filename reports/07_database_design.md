# 07 — PostgreSQL Database Design & Data Model

> **Database Name:** `ecommerce_analytics`  
> **Schemas:** `staging` · `warehouse` · `analytics`  
> **Loader Script:** [`scripts/03_load_postgres.py`](../scripts/03_load_postgres.py) (reads credentials from `.env` or environment variables; never hardcodes passwords)  
> **SQL Build Order:** `01_create_schemas.sql` → `02_create_staging_tables.sql` → CSV `COPY` → `03_create_dimensions.sql` → `04_create_fact_tables.sql` → `05_create_analytics_views.sql` → `07_validation_queries.sql` → `06_business_analysis.sql`

---

## 1. Architecture Overview (Medallion-Style 3-Schema Layout)

```mermaid
flowchart LR
    CSV["data/processed/*_clean.csv\n(9 cleaned UTF-8 CSVs)"] --> STG["staging schema\n(9 raw-aligned tables)"]
    STG --> DIM["warehouse schema\n(5 dimensions)"]
    STG --> FACT["warehouse schema\n(4 fact tables)"]
    DIM --> AN["analytics schema\n(9 reusable views)"]
    FACT --> AN
    AN --> BI["SQL Analysis · Excel · Power BI"]
```

- **`staging`:** Exact 1:1 typed landing zone for all 9 cleaned CSV files from Phase 2.
- **`warehouse`:** Star-schema-oriented dimensional model with explicit primary keys, foreign keys, `CHECK` constraints, and B-tree indexes.
- **`analytics`:** Pre-aggregated, join-safe views built so analysts, Excel, and Power BI can query metrics **without risking row multiplication**.

---

## 2. Dimension Tables (`warehouse`)

| Table | Grain (1 Row Represents) | Primary Key | Expected Rows | Key Attributes & Notes |
|---|---|---|---:|---|
| `dim_geography` | One valid 5-char Brazilian ZIP prefix | `zip_code_prefix CHAR(5)` | 19,011 | Median `latitude`/`longitude`, mode `city`/`state`, `sample_point_count`, `had_multiple_states`, `had_multiple_city_names`. |
| `dim_customer` | One order-scoped `customer_id` | `customer_id VARCHAR(32)` | 99,441 | Carries `customer_unique_id` (indexed — **use for retention!**), 5-char ZIP, normalized city/state, `has_geo_match`. |
| `dim_product` | One product SKU | `product_id VARCHAR(32)` | 32,951 | Portuguese name, authentic English name (`NULL` if untranslated), `product_category_display`, physical specs, 4 DQ flags. |
| `dim_seller` | One marketplace seller | `seller_id VARCHAR(32)` | 3,095 | 5-char ZIP, cleaned `seller_city`, `seller_city_raw`, `seller_state`, suspect/unknown flags, `has_geo_match`. |
| `dim_date` | One calendar date (`2016-09-01`–`2018-12-31`) | `date_key INTEGER` (`YYYYMMDD`) | 852 | `full_date`, `year`, `quarter`, `month`, `year_month`, `day_name`, `is_weekend`, `is_core_window`. |

---

## 3. Fact Tables (`warehouse`)

| Table | Grain (1 Row Represents) | Primary Key | Foreign Keys | Expected Rows |
|---|---|---|---|---:|
| `fact_orders` | **One customer order** | `order_id` | `customer_id` → `dim_customer`, `purchase_date_key` → `dim_date` | 99,441 |
| `fact_order_items` | **One line item inside an order** | `(order_id, order_item_id)` | `order_id` → `fact_orders`, `product_id` → `dim_product`, `seller_id` → `dim_seller` | 112,650 |
| `fact_payments` | **One payment transaction on an order** | `(order_id, payment_sequential)` | `order_id` → `fact_orders` | 103,886 |
| `fact_reviews` | **One review–order link** | `(review_id, order_id)` | `order_id` → `fact_orders` | 99,224 |

### Why Multiple Fact Tables Instead of One Giant Table?
Because `order_items`, `order_payments`, and `order_reviews` are all **independent 1:N children** of `fact_orders`. Flattening them directly creates row multiplication (measured in Phase 1: `+R$ 617,471.64` phantom item revenue and `+R$ 4,299,262.59` phantom payment value!). Separating them preserves exact truth at every grain.

---

## 4. Analytical Views (`analytics`)

| View | Grain | Primary Purpose |
|---|---|---|
| `vw_order_summary` | 1 row / `order_id` | Master safe order view: pre-aggregates items, payments, & reviews separately before `LEFT JOIN`ing to `fact_orders`. |
| `vw_monthly_performance` | 1 row / month | Delivered orders, unique buyers, revenue metrics, AOV, and MoM % growth (`LAG`). |
| `vw_customer_metrics` | 1 row / `customer_unique_id` | Delivered & all-status orders, spend, `One-Time` vs `Repeat`, and `<24h` split-order flag. |
| `vw_customer_retention` | 1 row / `(cohort_month, month_number)` | Monthly cohort retention matrix (delivered orders, core window `2017-01` to `2018-08`). |
| `vw_delivery_performance` | 1 row / valid delivered order | SLA lead times, calendar delay, delay buckets, same-state vs. interstate route flag. |
| `vw_category_performance` | 1 row / category | Items, orders, revenue share, avg item price, late delivery %, avg review score. |
| `vw_seller_performance` | 1 row / `seller_id` | Orders, revenue, late dispatch rate (excl. 2020 outliers), late delivery %, order-level review avg. |
| `vw_geographic_performance` | 1 row / `customer_state` | Customers, repeat rate %, orders, revenue, AOV, delivery SLA, review avg. |
| `vw_review_performance` | 1 row / `(review_id, order_id)` | Review score, comment flags, response time, pre-delivery review flag, linked delivery delay bucket. |

---

## 5. Official KPI Definitions

| KPI | Exact Definition in SQL |
|---|---|
| **Merchandise revenue** | `SUM(fact_order_items.price)` (item prices excluding freight) |
| **Freight revenue** | `SUM(fact_order_items.freight_value)` |
| **Gross merchandise value (GMV)** | `SUM(price + freight_value)` *(explicitly labeled item + freight)* |
| **Payment value** | `SUM(fact_payments.payment_value)` *(actual collected/recorded amount — **NOT** profit!)* |
| **Average order value (AOV)** | Selected revenue metric ÷ qualifying delivered orders |
| **Repeat purchase rate** | Unique `customer_unique_id` with ≥2 delivered orders ÷ total unique delivered customers |
| **Delivery delay (days)** | `order_delivered_customer_date::DATE - order_estimated_delivery_date::DATE` *(calendar days)* |
| **On-time delivery** | `delivered_date <= estimated_date` (`delivery_delay_days <= 0`) |
| **Late delivery** | `delivered_date > estimated_date` (`delivery_delay_days > 0`) |
| **Primary reporting population** | `order_status = 'delivered'` inside `2017-01-01` to `2018-08-31` (`is_core_window = TRUE`); all historical rows remain stored in the database |

---

## 6. Key Data Modeling Decisions & Limitations

1. **No hard FK from `dim_customer`/`dim_seller` to `dim_geography`:** Because **279** customer rows and **7** seller rows reference valid ZIP prefixes absent from `geolocation_clean.csv`. Instead, `has_geo_match` tracks coverage cleanly without dropping real orders.
2. **Calendar-date SLA comparison:** `order_estimated_delivery_date` is always stored at `00:00:00`. Comparing dates (`::DATE <= ::DATE`) prevents an order arriving on the promised date at `15:00` from being misclassified as "late."
3. **Preserving `NULL` on missing payment (`bfbd0f9b...`):** Leaving `payment_value` as `NULL` (with `has_payment = FALSE`) avoids falsely labeling a delivered order as `R$ 0.00`. Totals safely wrap `COALESCE(payment_value, 0)`.
4. **No fabricated translations or profitability metrics:** Missing category names appear as `'unknown'`; the 2 untranslated categories keep `product_category_name_english = NULL` and display their Portuguese slug. COGS, margins, discounts, and clickstream funnel data do not exist in this source dataset.
5. **ZIP codes stored as `CHAR(5)`:** Preserves leading zeros across PostgreSQL, Excel, and Power BI.
6. **Multi-seller review attribution caveat:** 1,278 orders involve >1 seller, yet reviews are submitted at the *order* level. Seller review averages therefore reflect shared order-level scores.
7. **Composite PK on `fact_reviews`:** Required because 789 `review_id`s appear across multiple orders and 547 orders have >1 review.
