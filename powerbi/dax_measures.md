# Power BI — DAX Measures Reference (`_Measures`)

> **Total Implemented Measures:** **62** across **6 Display Folders** inside the dedicated `_Measures` table in [`E-Commerce_Growth_Intelligence.SemanticModel/definition/tables/_Measures.tmdl`](E-Commerce_Growth_Intelligence.SemanticModel/definition/tables/_Measures.tmdl).  
> **Best Practices Applied:** `DIVIDE()` for safe division, `VAR`/`RETURN` for readability, `DISTINCTCOUNT(dim_customer[customer_unique_id])` (never `customer_id`), edge-month guards on `MoM`/`YoY`, and explicit separation of pre-delivery vs. post-delivery review timing.  
> **Important:** Targets below are **validation benchmarks from SQL/Python**, NOT hardcoded values inside the business measures. (Only `06 Validation` check measures subtract benchmark constants to test `diff = 0`.)

---

## 01 Executive (15 measures)

| Measure | DAX Expression | Format | Population / Target & Caveat |
|---|---|---|---|
| `Total Orders` | `DISTINCTCOUNT(fact_orders[order_id])` | `#,##0` | All order statuses (`99,441` all history) |
| `Delivered Orders` | `CALCULATE(DISTINCTCOUNT(fact_orders[order_id]), fact_orders[order_status] = "delivered")` | `#,##0` | Core window target: **`96,211`** |
| `Unique Customers` | `CALCULATE(DISTINCTCOUNT(dim_customer[customer_unique_id]), CROSSFILTER(fact_orders[customer_id], dim_customer[customer_id], Both), fact_orders[order_status] = "delivered")` | `#,##0` | Uses `customer_unique_id`! Core: `93,104` / All: **`93,358`** |
| `Merchandise Revenue` | `CALCULATE(SUM(fact_order_items[price]), fact_orders[order_status] = "delivered")` | `"R$" #,##0` | Excl. freight; **NOT profit**. Exact core value: **`R$ 13,181,027.13`** |
| `Freight Revenue` | `CALCULATE(SUM(fact_order_items[freight_value]), fact_orders[order_status] = "delivered")` | `"R$" #,##0` | Exact core value: **`R$ 2,192,092.88`** |
| `GMV` | `[Merchandise Revenue] + [Freight Revenue]` | `"R$" #,##0` | Item + freight. Exact core value: **`R$ 15,373,120.01`** |
| `Payment Value` | `CALCULATE(SUM(fact_payments[payment_value]), fact_orders[order_status] = "delivered")` | `"R$" #,##0.00` | Recorded payments; **NOT profit** |
| `Merchandise AOV` | `DIVIDE([Merchandise Revenue], [Delivered Orders])` | `"R$" #,##0.00` | Core target: **`R$ 137.00`** |
| `GMV AOV` | `DIVIDE([GMV], [Delivered Orders])` | `"R$" #,##0.00` | Core target: **`R$ 159.79`** |
| `Items Sold` | `CALCULATE(COUNTROWS(fact_order_items), fact_orders[order_status] = "delivered")` | `#,##0` | Core target: **`109,880`** |
| `Repeat Customers` | `CALCULATE(COUNTROWS(vw_customer_metrics), vw_customer_metrics[delivered_orders] >= 2)` | `#,##0` | All delivered history target: **`2,801`** |
| `Repeat Customer Rate` | `DIVIDE([Repeat Customers], CALCULATE(COUNTROWS(vw_customer_metrics), vw_customer_metrics[delivered_orders] > 0))` | `0.00%` | Raw repeat rate; target: **`3.00%`** |
| `Late Delivery Rate` | `DIVIDE([Late Orders], [Evaluated Delivered Orders])` | `0.00%` | Core target: **`6.79%`** |
| `Average Review Score` | `CALCULATE(AVERAGE(fact_reviews[review_score]), fact_orders[order_status] = "delivered")` | `0.00` | Core target: **`4.16`** (all reviews; observational) |
| `Low Review Rate` | `DIVIDE(CALCULATE(COUNTROWS(fact_reviews), fact_orders[order_status] = "delivered", fact_reviews[review_score] <= 2), CALCULATE(COUNTROWS(fact_reviews), fact_orders[order_status] = "delivered"))` | `0.00%` | 1–2★ share; core target: **`12.80%`** |

---

## 02 Revenue & Growth (6 measures)

- **`Previous Month Revenue`**: `CALCULATE([Merchandise Revenue], PREVIOUSMONTH(dim_date[full_date]))`
- **`MoM Revenue Growth %`**: Guards `PrevRev > 1000` so `2017-01` does not divide against `2016-12`'s single `R$ 10.90` order.
- **`Previous Year Revenue`**: `CALCULATE([Merchandise Revenue], SAMEPERIODLASTYEAR(dim_date[full_date]))`
- **`YoY Revenue Growth %`**: Guards **`CALCULATE(MIN(dim_date[full_date]), SAMEPERIODLASTYEAR(dim_date[full_date])) >= DATE(2017, 1, 1)`** so NO incomplete 2016 month (including Oct 2016's 265 orders) ever creates a misleading YoY %!
- **`Running Revenue`**: Cumulative `Merchandise Revenue` over `ALLSELECTED(dim_date[full_date])`.
- **`Revenue Share %`**: `DIVIDE([Merchandise Revenue], CALCULATE([Merchandise Revenue], ALLSELECTED(dim_date)))`.

---

## 03 Customer & Retention (8 measures)

- **`Unique Customers (All History)`**: `CALCULATE(COUNTROWS(vw_customer_metrics), vw_customer_metrics[delivered_orders] > 0)` (target: **`93,358`**; unaffected by core-window `dim_date` filter — distinct from core `Unique Customers` = **`93,104`**!).
- **`One-Time Customers`**: `vw_customer_metrics[delivered_orders] = 1` (target: **`90,557`**).
- **`Multi-Day Repeat Customers`**: `vw_customer_metrics[is_true_multiday_repeat] = TRUE()` (target: **`1,991`**).
- **`Multi-Day Repeat Customer Rate`**: Sensitivity check (`>=24h` gap; target: **`2.13%`**). *Not verified session tracking.*
- **`Sub-24h Only Repeat Customers`**: Buyers whose repeat orders all occurred within 24h (target: **`810`**).
- **`Revenue per Unique Customer`**: `DIVIDE([Merchandise Revenue], [Unique Customers])` *(historical spend — **NOT** predictive CLV!)*.
- **`Customer Frequency`**: `DIVIDE([Delivered Orders], [Unique Customers])`.
- **`Cohort Retention %`**: `IF(HASONEVALUE(vw_customer_retention[month_number]), DIVIDE(SUM(vw_customer_retention[active_customers]), SUM(vw_customer_retention[cohort_size])))` — **guarded against double-counting denominators in matrix totals!**

---

## 04 Delivery & Satisfaction (13 measures)

- **`Evaluated Delivered Orders`**, **`On-Time Orders`**, **`Late Orders`**, **`On-Time Rate`**, **`Average Delivery Days`**, **`Average Delay Days`**
- **`Late Review Score`**, **`On-Time Review Score`**, **`Review Score Gap`** (`Late - On-Time`)
- **`Low Review Rate - Late`**, **`Low Review Rate - On-Time`**
- **`Post-Delivery Late Review Score`**: Excludes `is_review_before_delivery = TRUE()` *(sensitivity check!)*.
- **`Pre-Delivery Survey Share`**: Exposes the `83.6%` pre-delivery survey trigger rate on late orders!

*(Caveat: Observational association does NOT prove delivery delays cause lower ratings.)*

---

## 05 Seller & Category (6 measures)

- **`Active Sellers`**, **`Revenue per Active Seller`**, **`Seller Revenue Rank`** (`RANKX` dense), **`Seller Revenue Share %`**, **`Category Revenue Share %`**, **`Top 5% Seller Concentration`** (`TOPN` dynamic).

*(Caveat: `1,278` multi-seller orders share 1 order-level review score.)*

---

## 06 Validation (14 measures — powers Page 7 `7. Reconciliation & Audit`)

- **Diff checks (4):** `GMV Check Diff` (`0.00`), `Core Delivered Orders Check` (`0`), `Core Revenue Check` (`0.00`), `All-History Customer Check` (`0`) — core checks apply `REMOVEFILTERS(dim_date), dim_date[is_core_window] = TRUE()`.
- **Live `Actual | Expected | PASS/FAIL` audit cards (10):**
  `Audit Delivered Orders (Core)`, `Audit Merch Revenue (Core)`, `Audit Freight Revenue (Core)`, `Audit GMV (Core)`, `Audit Unique Customers (Core)`, `Audit Unique Customers (All Hist.)`, `Audit Repeat Buyers (All Hist.)`, `Audit Repeat Rate (All Hist.)`, `Audit Late Delivery Rate (Core)`, `Audit Avg Review Score (Core)`.
