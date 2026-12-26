# Analytical, Data & Deliverable Limitations

Documenting boundaries honestly is essential for interview-defensible analytics. Every limitation below reflects an actual constraint observed in the data, tooling, or verification scope.

---

## 1. Dataset & Business-Context Limitations

- **Historical Snapshot (`2016–2018`):** All orders reflect historical Olist Brazilian marketplace operations from September 2016 through October 2018 (core window: January 2017 – August 2018). Findings **do not** describe current Brazilian e-commerce trends, inflation-adjusted prices, or post-2018 logistics performance.
- **No Profitability Data:** Cost of goods sold (COGS), seller commissions, carrier shipping costs, payment gateway fees, refunds, taxes, and customer acquisition costs (CAC) are absent. **Merchandise revenue, GMV, and payment value are NOT profit.**
- **No Discount / Promotion Analysis:** `voucher` appears only as a payment type — coupon codes, pre-discount list prices, and campaign attribution do not exist.
- **No Purchase Funnel:** Website visits, sessions, cart additions, checkout abandonments, and product impressions are absent; funnel conversion cannot be measured.
- **Incomplete Edge Months:** `2016-09`–`2016-12` and `2018-09`–`2018-10` contain partial/sparse activity and are excluded from the 20-month core window (`is_core_window = TRUE`), while preserved in PostgreSQL for audit completeness.
- **Missing Optional Attributes:** Portuguese review comment messages are `58.7%` blank (no NLP sentiment model built); product category translations have minor unmapped/missing rows retained as explicit unknowns during cleaning.
- **Geolocation Outliers:** `4` corrupt non-Brazil ZIP prefixes (`18243`, `78131`, `83252`, `95130`) were excluded when building the 19,011-row ZIP centroid table; legitimate island coordinates (`53990`, Fernando de Noronha) were retained.

---

## 2. Analytical & Statistical Limitations

- **Correlation ≠ Causation:** Late-delivery vs. review-score comparisons are strictly observational. Controlled A/B experiments are required to estimate causal rating recovery or revenue impact.
- **Pre-Delivery Survey-Timing Bias:** `83.6%` of late-order reviews (`5,357 / 6,406`) — and `100%` of `15+` day late orders — were submitted *before* actual delivery arrived. Filtering strictly to post-delivery reviews removes almost all severely delayed orders, causing severe selection bias in the opposite direction. Both populations are reported transparently side by side.
- **24-Hour Repeat Threshold Assumption:** Separating `<24h` vs. `>=24h` repeat purchases is a **sensitivity check**, not confirmed shopping-session identification. Multi-order checkouts could be deliberate separate purchases or split carts.
- **No Definitive Churn or Predictive CLV:** With a `2.13%` multi-day repeat rate and a 20-month core observation window (right-censoring recent cohorts), inactivity cannot be labeled true churn, and historical revenue per customer (`R$ 141.62` mean) is **not** predictive lifetime value (CLV).
- **Multi-Seller Review Attribution:** `1,278` multi-seller orders share one order-level review record; seller-level rating averages should not be treated as independent customer ratings for each item sold.
- **Illustrative Scenarios:** Retention and SLA scenarios in Excel/Python/Power BI assume constant historical AOV and rating splits without accounting for marketing costs, elasticity, or operational expense.

---

## 3. Core-Window vs. All-History Population Differences

| Scope | Orders | Unique Customers | Late Delivery Rate | Primary Use |
|---|---:|---:|---:|---|
| **Core Window (`2017-01`–`2018-08`)** | `96,211` | `93,104` | `6.79%` (`6,531 / 96,184`) | Revenue trends, SLA KPIs, executive cards |
| **All Delivered History (`2016-09`–`2018-08`)** | `96,478` | `93,358` | `6.77%` (`6,534 / 96,447`) | Repeat buyer retention, cohorts, RFM, seller Pareto |

Always verify which population a metric uses before comparing across visuals or tools.

---

## 4. Tooling & Verification Limitations

- **Excel Native PivotTables:** `excel/E-Commerce_Executive_Analytics.xlsx` uses **1,195 live formula-driven summaries and 19 real Excel Tables** (`Data_*` tabs) rather than native PivotTables, because `openpyxl` cannot reliably author live PivotCaches without risking file corruption.
- **Excel Lookup Compatibility:** `INDEX/MATCH` is used instead of `XLOOKUP` so the workbook works cleanly across Excel 2010–365 with zero `#NAME?` errors.
- **Power BI Static Insights:** Insight callout textboxes on Power BI Pages 1, 3, and 6 summarize verified historical findings and **do not dynamically change** when slicers are applied (labeled explicitly in-report).
- **Power BI Visual-Verification Scope:** The user personally opened, refreshed, and visually verified **Page 1 (`1. Executive Overview`)** and **Page 7 (`7. Reconciliation & Audit`, all 10 live checks PASS)**. **Pages 2–6 and all interactive cross-filter/slicer combinations have not yet been independently visually verified.**
- **Dashboard Screenshots:** No Power BI or Excel UI screenshots are committed yet — only the Python-exported charts in `analysis/outputs/charts/`. See [screenshot_guide.md](screenshot_guide.md) to add them.
- **Raw Data Excluded from Git:** The 9 raw CSVs and 9 processed CSVs (~193 MB total) are excluded via `.gitignore`; reproducing the pipeline requires downloading the public Olist dataset from Kaggle.
