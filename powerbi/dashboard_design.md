# Power BI — Dashboard Design & Page Architecture

> **Format:** 16:9 (`1280 × 720`), `FitToPage`, PBIR Enhanced Report Format (`v2.0.0`)  
> **Custom Theme:** [`ecommerce_theme.json`](E-Commerce_Growth_Intelligence.Report/StaticResources/RegisteredResources/ecommerce_theme.json) (`OlistExecutiveNavy`: `#1B4F72` Navy, `#2E86AB` Steel, `#148F77` Teal, `#D68910` Amber, `#C0392B` Crimson, `#F8FAFC` light background)

## 7 Report Pages (88 Total Visuals · 0 Overlaps · 0 Out-of-Bounds)

| # | Page Display Name | Visuals | Core Components & Analytical Purpose |
|---|---|---:|---|
| 1 | `1. Executive Overview` | 15 | Title, subtitle, **Dropdown** Date & State slicers, 6 KPI cards (`R$ 13.18M`, `R$ 15.37M`, `96,211`, `93,104`, `3.00%`, `6.79%`), **Top 10 descending categories**, On-Time vs Late chart, static snapshot notice |
| 2 | `2. Revenue & Growth` | 15 | Dropdown slicers, 5 KPI cards (`R$ M` scaling), revenue/GMV line, MoM growth bar, AOV trend, weekday bar, category share bar |
| 3 | `3. Customer & Retention` | 12 | Dropdown State slicer, 5 all-history KPI cards, guarded cohort retention matrix, repeat mix chart, `<24h` vs `>=24h` sensitivity table, static caveat notice |
| 4 | `4. Delivery & Satisfaction` | 14 | Dropdown State & Pre-Delivery slicers, 6 KPI cards, monthly late-rate trend, delay-bucket chart, state late-rate bar, low-review + pre-delivery survey chart |
| 5 | `5. Seller & Category` | 11 | Dropdown Category & Seller State slicers, 4 KPI cards, category revenue & SLA charts, interactive Seller Leaderboard table |
| 6 | `6. Recommendations` | 8 | 5 static evidence-based action cards (Finding, Action, KPI, Risk/Limit) + 1 clearly labeled **Illustrative Scenarios** panel |
| 7 | `7. Reconciliation & Audit` | 13 | 10 live full-precision **`Actual | Expected | PASS/FAIL`** DAX audit cards + explicit tolerance notes |

## Design Standards
- **Executive Currency Scaling:** Headline revenue/GMV cards display `R$ 13.18M` / `R$ 15.37M` (`labelDisplayUnits = 1000000D`, `labelPrecision = 2D`), while **Page 7 (`Reconciliation & Audit`)** displays full exact `.00` precision.
- **Dropdown Slicers:** All slicers use `mode = 'Dropdown'` inside clean 56px header boxes (eliminates tiny vertical scrollbars).
- **Zero Overlaps / Out-of-Bounds:** Verified programmatically across all 7 pages (`88` visuals inside `1280×720`).
- **Static Snapshot Labeling:** Textboxes on Pages 1, 3, and 6 explicitly disclose that they are static historical findings unaffected by slicers.
- **Consistent Core Window Filter:** Report-level `filterConfig` sets `dim_date[is_core_window] = true` (`Jan 2017 – Aug 2018`), eliminating partial 2016 months from all monthly trend charts.
- **Clean Page 1 Delivery Visual:** `p1_ch_del` filters `delivery_status IN ('On Time', 'Late')` to avoid cluttering the executive overview with anomaly/non-delivered categories.
- **Currency:** Formatted as Brazilian Reais (`"R$" #,##0` on headline cards; `"R$" #,##0.00` in validation/detail measures).
- **Accessible Contrast:** Dark slate text (`#1E293B`) on clean light canvas (`#F8FAFC`), amber/crimson reserved exclusively for late-delivery and data-caveat alerts.
- **No Misleading Claims:** Explicit banners distinguish merchandise revenue from profit, observational correlation from causation, and illustrative scenarios from forecasts.
