# 09 — Python Exploratory, Statistical & Business Analysis Summary

> **Phase:** 4 — Python Analysis & Statistical Validation  
> **Primary Data Source:** Live **PostgreSQL 18.6** database (`ecommerce_analytics`, `analytics.*` views) queried via SQLAlchemy 2.1.10 + psycopg 3.3.11  
> **Master Pipeline:** [`analysis/run_all.py`](../analysis/run_all.py) — completed in **72.2s** (exit code `0`)  
> **Outputs Generated:** **21 PNG charts** (`240 DPI`) in [`analysis/outputs/charts/`](../analysis/outputs/charts/) · **21 summary CSV tables** in [`analysis/outputs/tables/`](../analysis/outputs/tables/)

---

## 1. Objective, Scope & KPI Definitions

- **Objective:** Validate SQL findings independently in Python, perform formal statistical testing on delivery SLA vs. customer ratings, measure cohort retention and RFM segments, quantify seller Pareto concentration, and translate verified evidence into prioritized business recommendations.
- **Primary Analysis Period:** **January 2017 – August 2018** (20 complete operating months; `is_core_window = TRUE`), delivered orders (`order_status = 'delivered'`). *Exceptions explicitly noted:* customer retention/RFM and seller/category totals use **all delivered history** (`93,358` unique customers / `96,478` delivered orders) so no repeat buyer or historical SKU is excluded.
- **KPI Definitions:**
  - **Merchandise Revenue:** `SUM(price)` (excluding freight)
  - **Freight Revenue:** `SUM(freight_value)`
  - **Gross Merchandise Value (GMV):** `SUM(price + freight_value)`
  - **Payment Value:** `SUM(payment_value)` *(actual recorded payments — **NOT** profit!)*
  - **AOV:** Revenue ÷ qualifying delivered orders
  - **Delivery Delay:** `delivered_date − estimated_date` (calendar days; `<= 0` = On Time, `> 0` = Late)
  - **Repeat Purchase Rate:** Unique `customer_unique_id` with `>= 2` delivered orders ÷ total unique delivered customers (reported both **raw** and **multi-day `>= 24h` gap**)

---

## 2. Verified Key Findings

### A. Revenue & Growth (Core Window `2017-01` to `2018-08`)
- **Delivered Orders:** **96,211** | **Unique Customers:** **93,104** | **Items Sold:** **109,880**
- **Merchandise Revenue:** **`R$ 13,181,027.13`** (exact match to SQL!) | **Freight:** **`R$ 2,192,092.88`** | **GMV:** **`R$ 15,373,120.01`** | **Payment Value:** **`R$ 15,375,875.44`**
- **AOV:** **`R$ 137.00`** (merchandise) | **`R$ 159.79`** (GMV)
- **Peak Month:** **November 2017** (`7,289` orders, **`R$ 987,765.37`** merchandise revenue, `+52.37%` MoM), followed by `-26.50%` December pullback and 2018 stabilization around `R$ 826k–R$ 978k`/month.
- **Category Concentration:** Top **10 categories** generate **`62.47%`** of core merchandise revenue.
- **Weekday Seasonality:** Weekdays outperform weekends — Monday peaks (`16.28%` order share) vs. Saturday lowest (`10.93%`).

Charts: [01_monthly_revenue_trend.png](../analysis/outputs/charts/01_monthly_revenue_trend.png) · [02_monthly_order_volume.png](../analysis/outputs/charts/02_monthly_order_volume.png) · [03_mom_revenue_growth.png](../analysis/outputs/charts/03_mom_revenue_growth.png) · [04_category_revenue_contribution.png](../analysis/outputs/charts/04_category_revenue_contribution.png) · [05_seasonality_day_of_week.png](../analysis/outputs/charts/05_seasonality_day_of_week.png)

### B. Customer Retention, Cohorts & Historical RFM (`customer_unique_id`)
- **Unique Delivered Customers (All History):** **93,358** | **One-Time Buyers:** **90,557 (`97.00%`)**
- **Raw Repeat Buyers (`>= 2` delivered orders):** **2,801 (`3.00%`)**
- **Multi-Day Repeat Buyers (`>= 24h` gap):** **1,991 (`2.13%`)** | **Sub-24h-Only Repeat:** **810 (`0.87%`)** *(flagged separately — we do not assume `< 24h` orders are necessarily the same session!)*
- **Repeat-Order Intervals (`n = 3,120` consecutive gaps):** **`922` (`29.55%`)** occur in **`< 24 hours`**; overall median gap is **`29.5` days** vs. **`71.4` days** among multi-day (`>= 24h`) gaps!
- **Monthly Cohort Retention (`14` cohorts, `2017-01` to `2018-02`):** All `M0 = 100.0%`; **`M1–M6` consistently stay below `0.75%`** (`M1` ranges `0.18%`–`0.72%`).
- **Cumulative Customer Spend Quantiles:** `P10 = R$ 25.98` | `P25 = R$ 47.65` | **`P50 (Median) = R$ 89.73`** | `P75 = R$ 154.74` | `P90 = R$ 279.99` | `P99 = R$ 1,004.99` | **`Mean = R$ 141.62`** | `Max = R$ 13,440.00`.
- **Historical RFM Segments** *(fixed observation date **`2018-09-01`**; custom `F` buckets because `97%` have `F=1`; historical description, **NOT** predictive LTV)*:
  - `One-Time High-Value Older` (`10,934` / `11.71%` buyers): **`29.18%`** of revenue (`R$ 3,857,968.85`)
  - `One-Time High-Value Recent` (`10,727` / `11.49%` buyers): **`28.66%`** of revenue (`R$ 3,789,738.32`)
  - `One-Time Recent (Core)` (`34,410` / `36.86%`): `18.51%` of revenue
  - `One-Time Older / Dormant` (`34,486` / `36.94%`): `18.14%` of revenue
  - `High-Value Multi-Day Repeat` (`1,263` / `1.35%`): `3.52%` of revenue (avg `R$ 368.85`)
  - `Sub-24h Repeat (Possible Split)` (`810` / `0.87%`): `1.45%` of revenue
  - `Standard Multi-Day Repeat` (`728` / `0.78%`): `0.54%` of revenue

Charts: [06_purchase_frequency_distribution.png](../analysis/outputs/charts/06_purchase_frequency_distribution.png) · [07_cohort_retention_heatmap.png](../analysis/outputs/charts/07_cohort_retention_heatmap.png) · [08_rfm_segment_distribution.png](../analysis/outputs/charts/08_rfm_segment_distribution.png) · [09_repeat_purchase_intervals.png](../analysis/outputs/charts/09_repeat_purchase_intervals.png) · [10_customer_revenue_distribution.png](../analysis/outputs/charts/10_customer_revenue_distribution.png)

### C. Delivery Performance & Statistical Hypothesis Testing (Primary Investigation)
- **Evaluated Core Delivered Orders (Valid Timelines):** **96,184** (`On Time`: **89,653 / `93.21%`** | `Late`: **6,531 / `6.79%`**)
- **Statistical Test Results** *(Null hypothesis $H_0$: no difference in review distribution / low-rating share between On-Time and Late deliveries; Alternative $H_1$: distributions differ)*:

| Population | Test | On-Time (`n`) | Late (`n`) | On-Time Value | Late Value | Statistic | p-value | Effect Size | 95% CI |
|---|---|---:|---:|---:|---:|---:|---|---|---|
| **All Reviews** | **Mann–Whitney U** | 89,662 | 6,406 | Mean `4.29`★ (Med `5.0`) | Mean `2.27`★ (Med `1.0`) | `103,947,311` | `< 1e-300` (`0.000e+00`) | **`r_rb = -0.6381`** *(large)* | N/A |
| **All Reviews** | **Two-Proportion z-test (1–2★ %)** | 89,662 | 6,406 | `9.25%` | `62.41%` | `z = 123.06` | `< 1e-300` (`0.000e+00`) | **`+53.16 pp`** | **`[+51.96, +54.36] pp`** |
| **All Reviews** | **Spearman Correlation** | 89,662 | 6,406 | — | — | `ρ = -0.1773` | `< 1e-300` (`0.000e+00`) | `ρ = -0.1773` | N/A |
| **Post-Delivery Only** *(Sensitivity)* | **Mann–Whitney U** | 86,722 | **1,049** | Mean `4.29`★ (Med `5.0`) | Mean `3.78`★ (Med `4.0`) | `35,027,708.5` | `1.777e-49` | **`r_rb = -0.2299`** *(small–mod.)* | N/A |
| **Post-Delivery Only** *(Sensitivity)* | **Two-Proportion z-test (1–2★ %)** | 86,722 | **1,049** | `9.23%` | `18.40%` | `z = 10.15` | `< 1e-23` (`0.000e+00`) | **`+9.17 pp`** | **`[+6.82, +11.52] pp`** |
| **Post-Delivery Only** *(Sensitivity)* | **Spearman Correlation** | 86,722 | **1,049** | — | — | `ρ = -0.0578` | `8.435e-66` | `ρ = -0.0578` | N/A |

- **Delay Bucket & Survey-Timing Bias Table:**

| Delay Bucket | Orders | Reviews (All) | Avg Score (All) | % 1–2★ (All) | Post-Deliv. Reviews | % Pre-Delivery Survey | Avg Score (Post-Deliv.) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Early (>5 days) | 79,487 | 79,512 | **4.31**★ | 8.99% | 77,095 | 3.0% | 4.31★ |
| Early (1–5 days) | 8,875 | 8,859 | 4.15★ | 11.11% | 8,408 | 5.1% | 4.15★ |
| Exact Due Date | 1,291 | 1,291 | 4.03★ | 12.39% | 1,219 | 5.6% | 4.03★ |
| Late (1–3 days) | 1,869 | 1,855 | **3.29**★ | 32.18% | 953 | 48.6% | 3.76★ |
| Late (4–7 days) | 1,802 | 1,756 | **2.10**★ | 67.65% | 95 | **94.6%** | 3.99★* |
| Late (8–14 days) | 1,478 | 1,452 | **1.68**★ | 80.03% | 1 | **99.9%** | 3.00★* |
| Late (15+ days) | 1,382 | 1,343 | **1.73**★ | 78.26% | **0** | **100.0%** | *N/A* |

*\*Critical Analytical Caveat:* **83.6%** of all late-order reviews (`5,357` of `6,406`)—and **100%** of `15+` day late orders—were submitted *before* delivery arrived because Olist triggered review surveys near the promised date. Thus, excluding pre-delivery reviews removes almost all severely delayed orders! Furthermore, **observational association does NOT prove causation.**

Charts: [11_delivery_status_avg_review.png](../analysis/outputs/charts/11_delivery_status_avg_review.png) · [12_delivery_status_low_rating_pct.png](../analysis/outputs/charts/12_delivery_status_low_rating_pct.png) · [13_review_score_by_delay_bucket.png](../analysis/outputs/charts/13_review_score_by_delay_bucket.png) · [14_monthly_late_delivery_rate.png](../analysis/outputs/charts/14_monthly_late_delivery_rate.png) · [15_state_late_delivery_rate.png](../analysis/outputs/charts/15_state_late_delivery_rate.png) · [16_delivery_delay_distribution.png](../analysis/outputs/charts/16_delivery_delay_distribution.png)

### D. Seller & Category Performance
- **Active Delivered Sellers:** **2,970** (`425` sellers have `>= 50` delivered orders and valid dispatch/review metrics).
- **Seller Revenue Concentration (Pareto):**
  - **Top 1% (`30` sellers):** **`25.92%`** of revenue
  - **Top 5% (`149` sellers):** **`53.06%`** of revenue
  - **Top 10% (`297` sellers):** **`67.11%`** of revenue
  - **Top 20% (`594` sellers):** **`82.29%`** of revenue
  - **Bottom 80% (`2,376` sellers):** **`17.71%`** of revenue
- **Seller Risk Highlight:** Top-5 seller `7c67e144...` (`R$ 186,570.05` merch revenue) shows **`30.70%` late dispatch** and **`3.35`★** avg order review score (note: multi-seller orders share one order-level review).
- **Category Delivery/Rating Risk:** Among categories with `>= 200` orders, `audio` (`11.8%` late), `home_confort` (`9.5%`), and `office_furniture` (`8.1%` late / `3.51`★) carry elevated SLA & satisfaction risk; high-volume `bed_bath_table` averages `3.92`★ vs. marketplace `4.16`★.

Charts: [17_seller_pareto_curve.png](../analysis/outputs/charts/17_seller_pareto_curve.png) · [18_seller_revenue_concentration.png](../analysis/outputs/charts/18_seller_revenue_concentration.png) · [19_top10_categories_rev_vs_review.png](../analysis/outputs/charts/19_top10_categories_rev_vs_review.png) · [20_category_delivery_performance.png](../analysis/outputs/charts/20_category_delivery_performance.png) · [21_seller_performance_scatter.png](../analysis/outputs/charts/21_seller_performance_scatter.png)

---

## 3. Prioritized Business Recommendations (Full table in [`05_business_recommendations.csv`](../analysis/outputs/tables/05_business_recommendations.csv))

1. **Delivery Operations (`P1 - Critical`):** Re-benchmark carriers on RJ (`12.1%` late) and Northeast corridors (AL `21.5%`, MA `17.5%`); onboard regional sellers outside SP.
2. **Customer Satisfaction (`P1 - Critical`):** Move review survey triggers strictly *post-delivery* and send proactive SLA alerts when dispatch slips past `shipping_limit_date`.
3. **Customer Retention (`P1 - High`):** A/B test Day 7/Day 30 win-back flows targeting one-time high-value buyers (`R$ 250+`) and replenishable categories (`health_beauty`).
4. **Seller Risk Management (`P2 - High`):** Enforce dispatch SLA scorecards for top-5% revenue sellers (starting with `7c67e144...`) and diversify backup suppliers.
5. **Category Strategy (`P2 - Medium`):** Audit packaging/descriptions/carrier fit for bulky & under-rated categories (`office_furniture`, `bed_bath_table`).

**Illustrative Retention Scenarios** *(explicitly NOT forecasts or profit estimates)*:
- **`+0.5 pp` multi-day repeat rate** (`+467` extra buyers × `R$ 137.00` merch AOV) = **`R$ 63,979.00`** illustrative incremental merchandise revenue (`0.49%` of core revenue).
- **`+1.0 pp` multi-day repeat rate** (`+934` extra buyers × `R$ 137.00` merch AOV) = **`R$ 127,958.00`** illustrative incremental merchandise revenue (`0.97%` of core revenue).

---

## 4. Pipeline Validations Passed

- Live PostgreSQL connection & all 9 `analytics.*` views verified.
- Core window date bounds (`2017-01` to `2018-08`, `20` months) verified.
- Zero duplicate `order_id`s in `vw_order_summary` & `vw_delivery_performance`; zero duplicate `customer_unique_id`s in `vw_customer_metrics`.
- Financial reconciliation exact: `merch = R$ 13,181,027.13`, `GMV = R$ 15,373,120.01`, `payment = R$ 15,375,875.44`, `category sum == seller sum == R$ 13,221,498.11` (all delivered history).
- Cohort matrix valid (`14` cohorts, all `M0 = 100.0%`); RFM population exact (`93,358`).
- Delay buckets mutually exclusive & exhaustive (`96,184` orders).
- All 21 PNG charts and 21 CSV tables saved cleanly.

---

## 5. Key Limitations & Reproduction Instructions

- **Limitations:** No COGS/profit/margin/CAC data; no discount codes or website clickstream funnel; short ~20-month window causes right-censoring on recent cohorts; pre-delivery review timing bias on late orders; shared order-level reviews on `1,278` multi-seller orders; observational analysis cannot prove causation.
- **Reproduce End-to-End (from project root, with `.env` configured):**
  ```powershell
  python analysis/run_all.py
  ```
  Each script (`01` through `05`) can also be executed individually from the project root.
