# Business Insights & Evidence-Based Recommendations

This document synthesizes verified findings across SQL (`ecommerce_analytics`), Python (`analysis/run_all.py`), Excel (`excel/E-Commerce_Executive_Analytics.xlsx`), and Power BI (`powerbi/E-Commerce_Growth_Intelligence.pbip`). Core-window metrics cover **January 2017 – August 2018** (`20` complete months, delivered orders) unless explicitly marked **All History**.

---

## 1. Findings by Analytical Pillar

### A. Revenue & Growth (`Core Window`)
- Delivered orders totaled **`96,211`** from **`93,104`** unique buyers (`customer_unique_id`), generating **`R$ 13,181,027.13`** in merchandise revenue (`price` only), **`R$ 2,192,092.88`** in freight, and **`R$ 15,373,120.01`** in GMV (`price + freight`).
- Recorded payment value on core delivered orders totaled **`R$ 15,375,875.44`** — *not* profit, as COGS, carrier cost, commissions, and taxes are absent.
- **Peak month:** November 2017 (`7,289` orders, **`R$ 987,765.37`** merchandise revenue, `+52.37%` MoM), followed by a `-26.50%` December pullback and steady 2018 volume around `R$ 826k–R$ 978k`/month.
- **Seasonality:** Weekdays outperform weekends — Monday leads (`16.28%` of orders) and Saturday trails (`10.93%`).
- **Category concentration:** Top 10 categories drive **`62.47%`** of core merchandise revenue.

### B. Customer Retention & Historical RFM (`All Delivered History: 2016-09 to 2018-08`)
- **`93,358`** unique delivered customers placed `96,478` delivered orders (`R$ 13,221,498.11` merchandise revenue).
- **`90,557` (`97.00%`)** bought once. **`2,801` (`3.00%`)** placed `>= 2` delivered orders (**raw repeat rate**).
- Separating purchase timing reveals **`1,991` (`2.13%`)** repeat buyers waited **`>= 24 hours`** between orders, while **`810` (`0.87%`)** only had `< 24h` repeat orders (potentially split carts or re-orders — *not assumed to be verified single sessions*).
- Among `3,120` consecutive repeat intervals, **`922` (`29.55%`)** occurred in `< 24h`. Median gap is **`29.5` days** overall versus **`71.4` days** for `>= 24h` intervals.
- **Cohort retention:** Across `14` monthly cohorts (`2017-01`–`2018-02`), `M1` ranges `0.18%–0.72%`, and `M1–M6` never exceed `0.75%`.
- **Spend skew:** `P10 = R$ 25.98`, `P50 = R$ 89.73`, `P90 = R$ 279.99`, `P99 = R$ 1,004.99`, `Mean = R$ 141.62`, `Max = R$ 13,440.00`.
- **Historical RFM (`2018-09-01` cutoff):** Descriptive only — `One-Time High-Value Older` (`11.71%` of buyers) and `One-Time High-Value Recent` (`11.49%`) together represent **`57.84%`** of historical merchandise revenue.

### C. Delivery Reliability & Satisfaction *(Observational — Non-Causal)*
- Of **`96,184`** valid core delivered timelines, **`89,653` (`93.21%`)** arrived on or before estimated delivery (`avg 12.54 days`, `median 10.21 days`, vs. `avg estimated 23.65 days`), and **`6,531` (`6.79%`)** arrived late.
- **Temporal spike:** March 2018 late rate peaked at **`18.96%`**; June 2018 recovered to **`1.16%`**.
- **Regional disparity:** Selected high-late corridors vs. `SP`:
  - `AL`: **`21.46%`** late (`85 / 396`, `24.52d` avg, `3.85★`)
  - `MA`: **`17.53%`** late (`125 / 713`, `21.54d` avg, `3.83★`)
  - `SE`: **`15.36%`** late (`51 / 332`, `21.44d` avg, `3.90★`)
  - `RJ` *(major volume)*: **`12.14%`** late (`1,495 / 12,310`, `15.30d` avg, `3.97★`)
  - `SP` *(benchmark)*: **`4.50%`** late (`1,817 / 40,387`, `8.74d` avg, `4.25★`)
- **Review-score gap & statistical tests:**
  - **All reviews:** On-Time (`n=89,662`) **`4.29★`** (`9.25%` 1–2★) vs. Late (`n=6,406`) **`2.27★`** (`62.41%` 1–2★); Mann–Whitney U `= 103,947,311`, `p < 1e-300`, `r_rb = -0.6381`; low-review gap **`+53.16 pp`** (`95% CI [+51.96, +54.36] pp`).
  - **Post-delivery only (sensitivity):** On-Time (`n=86,722`) **`4.29★`** (`9.23%` 1–2★) vs. Late (`n=1,049`) **`3.78★`** (`18.40%` 1–2★); `U = 35,027,708.5`, `p = 1.777e-49`, `r_rb = -0.2299`; low-review gap **`+9.17 pp`** (`95% CI [+6.82, +11.52] pp`).
- **Survey-timing bias:** **`83.6%`** of late-order reviews (`5,357 / 6,406`) — and **`100%`** of `15+` day late orders (`1,343 / 1,343`) — were submitted *before* delivery arrived. Because severe delays are stripped out of the post-delivery subset, the true rating gap likely lies between the two estimates and cannot be proven causal without an experiment.

### D. Seller & Category Concentration (`All Delivered History`)
- Across **`2,970`** active delivered sellers:

| Seller Tier | Sellers | Delivered Orders | Merchandise Rev (`R$`) | Share | Cumulative |
|---|---:|---:|---:|---:|---:|
| Top 1% | 30 | 21,537 | `3,427,664.05` | `25.92%` | `25.92%` |
| Top 1%–5% | 119 | 23,241 | `3,588,220.65` | `27.14%` | **`53.06%`** |
| Top 5%–10% | 148 | 14,142 | `1,857,191.67` | `14.05%` | `67.11%` |
| Top 10%–20% | 297 | 16,106 | `2,006,583.27` | `15.18%` | `82.29%` |
| Bottom 80% | 2,376 | 22,793 | `2,341,838.47` | `17.71%` | `100.00%` |

- **High-revenue SLA risk example:** Top-5 seller `7c67e144...` generated **`R$ 186,570.05`** with **`30.70%`** late dispatch and **`3.35★`** average review score.
- **Category spread:** `health_beauty` (`R$ 1,233,131.72`, `9.33%`), `watches_gifts` (`R$ 1,166,176.98`, `8.82%`), and `bed_bath_table` (`R$ 1,023,434.76`, `7.74%`, `3.92★`, `7.4%` late) lead revenue; `office_furniture` (`R$ 268,154`) lags at **`3.51★`** and **`8.1%`** late.

---

## 2. Prioritized Recommendations

| Pillar | Priority | Proposed Action | Target KPI & Evaluation | Key Caveat |
|---|---|---|---|---|
| **1. Delivery Operations** | P1 — Critical | Re-benchmark carrier SLAs on `RJ` and Northeast (`AL`, `MA`, `SE`, `PI`, `CE`) corridors; recruit regional sellers/hubs outside `SP`. | Late rate % & median delivery days by state (2-quarter pre/post corridor comparison). | No carrier cost, distance, or disruption logs available. |
| **2. Customer Satisfaction** | P1 — Critical | Shift review survey triggers strictly post-delivery; send proactive alerts when seller handoff slips past `shipping_limit_date`. | Avg review score, 1–2★ share on delayed orders, % post-delivery surveys (A/B test vs. status quo). | Association ≠ causation; no refund or support-ticket reason data. |
| **3. Customer Retention** | P1 — High | Pilot Day-7 / Day-30 win-back lifecycle flows targeting `R$ 250+` one-time buyers and replenishable categories (e.g., `health_beauty`). | 90-day `>= 24h` repeat rate, `M1`/`M3` cohort retention (80/20 randomized holdout). | No CAC, opt-in status, attribution, or gross margin to calculate ROI. |
| **4. Seller Risk Mgmt** | P2 — High | Roll out tiered seller dispatch SLA scorecards (`<= shipping_limit_date`), coach high-GMV late-dispatch sellers, and diversify backup supply. | Top-20 seller late dispatch %, cancellation rate, % GMV from SLA-breaching sellers. | `1,278` multi-seller orders share one order-level review; no stockout logs. |
| **5. Category Strategy** | P2 — Medium | Audit packaging, sizing copy, and bulky-freight fit for `bed_bath_table` and `office_furniture`; test cross-sell bundles in `health_beauty` / `watches_gifts`. | Category avg rating, late rate %, Top-10 revenue share (improved SKUs vs. peers). | Portuguese comments are `58.7%` blank; return reasons unavailable. |

---

## 3. Illustrative Scenario Analysis *(NOT Forecasts or Profit)*

From `excel/E-Commerce_Executive_Analytics.xlsx` (`Scenario Model` tab) and `analysis/outputs/tables/05_illustrative_retention_scenarios.csv`:

- **Retention scenario (`93,358` unique buyers, `2.13%` baseline, `R$ 137.00` merch AOV):**
  - Low (`+0.25 pp`): `+233` buyers → **`R$ 31,921`** illustrative incremental merchandise revenue (`0.24%` of core merch).
  - Base (`+0.50 pp`): `+466` buyers (Excel rounded; `+467` / `R$ 63,979` unrounded in Python) → **`R$ 63,842`** (`0.48%`).
  - High (`+1.00 pp`): `+933` buyers (`+934` / `R$ 127,958` in Python) → **`R$ 127,821`** (`0.97%`).
- **Delivery SLA scenario (`96,184` valid orders, `6.79%` baseline late rate, `62.41%` vs. `9.25%` historical low-review rates):**
  - Low (`5.50%` late): `1,241` avoided late orders → `660` illustrative avoided 1–2★ reviews.
  - Base (`4.50%` late): `2,203` avoided late orders → `1,171` illustrative avoided 1–2★ reviews.
  - High (`3.00%` late): `3,645` avoided late orders → `1,938` illustrative avoided 1–2★ reviews.

All scenario figures are **top-line or count-based illustrations under stated assumptions** — never realized savings, guaranteed lift, or profit.

---

## Related Documentation
- Full statistical report: [../reports/09_python_analysis_summary.md](../reports/09_python_analysis_summary.md)
- SQL query summary: [../reports/08_sql_analysis_summary.md](../reports/08_sql_analysis_summary.md)
- Data limitations: [limitations.md](limitations.md)
