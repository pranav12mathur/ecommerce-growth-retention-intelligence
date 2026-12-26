# Portfolio Data & KPI Dictionary

Concise reference linking business definitions, formulas, table grains, and reporting populations. For complete column-level raw metadata and full DAX definitions, see:
- Column-level raw dictionary: [../reports/02_data_dictionary.md](../reports/02_data_dictionary.md)
- Warehouse schema & keys: [data_model.md](data_model.md)
- All 62 Power BI DAX measures: [../powerbi/dax_measures.md](../powerbi/dax_measures.md)

---

## 1. Core KPI Definitions

| KPI Name | Business Definition | Calculation Formula | Population | Verified Baseline | Caveat |
|---|---|---|---|---:|---|
| **Delivered Orders** | Qualifying fulfilled orders | `COUNT(DISTINCT order_id)` where `order_status = 'delivered'` | Core (`2017-01`–`2018-08`) | `96,211` | Excludes canceled/unavailable/edge-month orders |
| **Merchandise Revenue** | Gross item sales excluding shipping | `SUM(price)` | Core, delivered | `R$ 13,181,027.13` | **Not profit**; no COGS or discounts |
| **Freight Revenue** | Shipping charges billed to buyers | `SUM(freight_value)` | Core, delivered | `R$ 2,192,092.88` | Charged freight, not actual carrier cost |
| **GMV** | Total order merchandise + freight | `SUM(price + freight_value)` | Core, delivered | `R$ 15,373,120.01` | Differs slightly from payment value (`R$ 15,375,875.44`) |
| **Payment Value** | Recorded customer payment total | `SUM(payment_value)` (pre-agg by `order_id`) | Core, delivered | `R$ 15,375,875.44` | Includes voucher/installment rounding differences |
| **Merchandise AOV** | Avg item value per delivered order | `Merchandise Revenue / Delivered Orders` | Core, delivered | `R$ 137.00` | GMV AOV = `R$ 159.79` |
| **Unique Customers (Core)** | Distinct people ordering in core window | `DISTINCTCOUNT(customer_unique_id)` | Core, delivered | `93,104` | Never use `customer_id` (1:1 per order!) |
| **Unique Customers (All History)** | Distinct people across entire history | `DISTINCTCOUNT(customer_unique_id)` (`REMOVEFILTERS(dim_date)`) | All history, delivered | `93,358` | Includes `2016-09`–`2016-12` delivered buyers |
| **Raw Repeat Buyers** | People with `>= 2` delivered orders | Count of `customer_unique_id` w/ `order_count >= 2` | All history, delivered | `2,801` | Includes `< 24h` repeat orders |
| **Raw Repeat Rate** | Share of buyers placing `>= 2` orders | `Raw Repeat Buyers / Unique Customers (All History)` | All history, delivered | `3.00%` | Historical rate — not predictive retention |
| **Multi-Day Repeat Rate** | Buyers with consecutive gap `>= 24h` | `Multi-Day Repeat Buyers / Unique Customers (All History)` | All history, delivered | `2.13%` (`1,991`) | `24h` is a sensitivity assumption, not session ID |
| **Late Delivery Rate** | Valid deliveries past estimated date | `Late Orders / Valid Delivered Orders` (calendar date diff `> 0`) | Core, valid dates | `6.79%` (`6,531 / 96,184`) | All-history rate is `6.77%` (`6,534 / 96,447`) |
| **Average Delivery Days** | Mean elapsed purchase-to-delivery days | `AVG(delivered_ts − purchase_ts)` in seconds `/ 86,400` | Core, valid dates | `12.54` days | Median `10.21` days vs. `23.65` est. days |
| **Average Review Score** | Mean 1–5★ score on delivered orders | `AVG(review_score)` | Core, delivered w/ review | `4.16★` (`4.1561`) | `83.6%` of late reviews sent pre-delivery |
| **Low-Review Rate (1–2★)** | Share of reviews scoring 1 or 2 stars | `COUNT(score IN (1,2)) / COUNT(reviews)` | Core, delivered w/ review | `12.80%` | All-reviews late: `62.41%` vs. post-deliv late: `18.40%` |
| **Seller Concentration (Top 5%)** | Share of rev from top 5% active sellers | Top `149` sellers' `price` / total `price` | All history, delivered | `53.06%` | `2,970` active delivered sellers total |

---

## 2. Warehouse Table Grain Reference

| Schema.Table | Type | Primary Key | One Row Represents |
|---|---|---|---|
| `warehouse.dim_date` | Dimension | `date_key` (`YYYYMMDD`) | One calendar date (`is_core_window` flags `2017-01-01`–`2018-08-31`) |
| `warehouse.dim_customer` | Dimension | `customer_id` | One order-level customer alias (links to `customer_unique_id`) |
| `warehouse.dim_product` | Dimension | `product_id` | One unique SKU with English category name |
| `warehouse.dim_seller` | Dimension | `seller_id` | One marketplace seller & 5-digit ZIP prefix |
| `warehouse.dim_geography` | Dimension | `zip_code_prefix` | One valid Brazilian 5-digit ZIP prefix centroid (`19,011` rows) |
| `warehouse.fact_orders` | Fact | `order_id` | One customer order with lifecycle timestamps & quality flags |
| `warehouse.fact_order_items` | Fact | `(order_id, order_item_id)` | One purchased item line (`price`, `freight_value`, `seller_id`, `product_id`) |
| `warehouse.fact_payments` | Fact | `(order_id, payment_sequential)` | One payment transaction / installment record |
| `warehouse.fact_reviews` | Fact | `review_id` *(with `order_id` FK)* | One customer survey record (multiple reviews per order possible) |

---

## 3. Analytical Views (`analytics.*`)

1. `vw_order_summary` — join-safe order-grain summary combining pre-aggregated items, payments, reviews, and delivery SLA flags.
2. `vw_monthly_performance` — monthly delivered orders, revenue, freight, GMV, AOV, and MoM growth.
3. `vw_customer_metrics` — `customer_unique_id`-grain order counts, spend, repeat gaps, and multi-day flags.
4. `vw_customer_retention` — monthly acquisition cohort retention (`M0–M6+`).
5. `vw_delivery_performance` — order-level SLA, delay buckets, and review-timing flags.
6. `vw_category_performance` — merchandise revenue, volume, SLA, and reviews by English category.
7. `vw_seller_performance` — seller revenue, order volume, dispatch compliance, and review attribution.
8. `vw_geographic_performance` — state-level order, revenue, and SLA aggregates.
9. `vw_review_performance` — review score distributions and pre-/post-delivery sensitivity splits.

---

## 4. Key Formatting Standards

- **Currency:** Brazilian Real (`"R$ "#,##0.00`; executive Power BI cards use `R$ 13.18M` / `R$ 15.37M`).
- **ZIP Codes:** 5-character zero-padded strings (`01001`, never integers).
- **Percentages:** 2 decimal places (`3.00%`, `6.79%`, `53.06%`).
