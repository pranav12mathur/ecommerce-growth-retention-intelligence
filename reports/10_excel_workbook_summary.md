# 10 — Executive Excel Analytics Workbook Summary

> **Phase:** 5 — Professional Excel Executive Analytics Workbook  
> **Workbook Path:** [`excel/E-Commerce_Executive_Analytics.xlsx`](../excel/E-Commerce_Executive_Analytics.xlsx)  
> **File Size:** **197,532 bytes (~193 KB)** (after full Microsoft Excel recalculation & caching)  
> **Generator Script:** [`scripts/04_build_excel_workbook.py`](../scripts/04_build_excel_workbook.py)  
> **Formula Engine Validation:** Recalculated directly in **Microsoft Excel (`Office16\EXCEL.EXE`)** via `CalculateFullRebuild()` — **1,195 live formulas, 0 errors, 10 / 10 reconciliation checks PASS**.

---

## 1. Workbook Purpose & Sources

Provides an executive-ready, **formula-driven** Microsoft Excel deliverable powered by the verified Phase 4 Python summary tables (`analysis/outputs/tables/*.csv`) and cross-checked against Phase 3 PostgreSQL SQL totals (`ecommerce_analytics`). Zero raw data, processed data, or PostgreSQL objects were modified.

---

## 2. Worksheet Architecture (15 Sheets)

### Presentation & Analytical Sheets (8 Visible Tabs)
| # | Sheet Name | Tab Color | Purpose & Highlights | Formulas | Charts |
|---|---|---|---|---:|---:|
| 1 | `Executive Dashboard` | Navy | 8 formula-linked KPI cards, 5 native charts, 5 executive observations; gridlines hidden | 8 | 5 |
| 2 | `Revenue Analysis` | Steel | 20-month core window table, `GMV`, `AOV`, `MoM %` (`2017-01` blank), `RANK.EQ`, `SUMIFS`/`COUNTIFS` annual summary, conditional formatting | 244 | 2 |
| 3 | `Customer Retention` | Teal | `customer_unique_id` KPIs, raw vs `>=24h` repeat sensitivity, frequency table, M0–M6 cohort heatmap, RFM segments | 225 | 1 |
| 4 | `Delivery Satisfaction` | Amber | Valid core SLA KPIs, separated **All Reviews** vs **Post-Delivery Sensitivity**, delay buckets, all 27 states w/ CF | 272 | 2 |
| 5 | `Seller Category` | Slate | Pareto tiers, interactive **`INDEX/MATCH`** seller lookup box (`7c67e144...` default), Top 15 categories, Top 20 sellers | 319 | 2 |
| 6 | `Scenario Model` | Green | Interactive Low/Base/High retention & delivery scenarios, editable blue inputs, Excel Data Validation, non-causal labels | 36 | 1 |
| 7 | `Reconciliation` | Purple | Live 3-way SQL vs Python vs Excel audit (10 checks, explicit tolerances, conditional `PASS`/`FAIL`) | 91 | 0 |
| 8 | `Data Dictionary` | Gray | KPI definitions, formulas, populations, periods, sources, caveats, + 2-minute interviewer tour | 0 | 0 |

### Supporting Data Sheets (7 Visible `Data_*` Tabs with 19 Native Excel Tables)
- `Data_Monthly` (`tbl_monthly`, `tbl_weekday`)
- `Data_Customer` (`tbl_ret_summary`, `tbl_freq_dist`, `tbl_repeat_gaps`, `tbl_rfm`, `tbl_cust_quant`)
- `Data_Cohorts` (`tbl_cohorts` — stored as decimal fractions for exact `%` formatting)
- `Data_Delivery` (`tbl_deliv_kpi`, `tbl_stat_tests`, `tbl_delay_buckets`, `tbl_monthly_sla`, `tbl_state_sla`)
- `Data_Sellers` (`tbl_seller_tiers`, `tbl_top20_sellers`, `tbl_sellers50` — 425 active sellers ≥50 orders for `INDEX/MATCH` lookup)
- `Data_Categories` (`tbl_categories` — all 74 categories)
- `Data_Validation` (`tbl_val_baselines` — exact SQL & Python baselines + tolerances)

---

## 3. Excel Features & Formulas Verified

- **Total live formulas:** **1,195** (`0` errors across all 15 sheets after Excel full rebuild)
- **Functions genuinely implemented:** `SUM`, `AVERAGE`, `COUNTA`, `COUNTIF`, `COUNTIFS`, `SUMIFS`, `IF`, `IFERROR`, `INDEX`, `MATCH`, `RANK.EQ` (stored OOXML-safely as `_xlfn.RANK.EQ`), `ROUND`, `ABS`, `AND`
- **Native Excel Tables:** **19** structured tables with sorting/filtering
- **Native Excel Charts:** **13** (no overlap, clean titles, BRL/percentage number formats)
- **Conditional Formatting:** **9 individual rules** across 6 containers (MoM growth red/green, M1–M6 3-color cohort heatmap, state late-rate alerts, category `<4.0★` flag, seller `>=15%` late-dispatch flag, Reconciliation `PASS`/`FAIL`)
- **Data Validation:** **2** decimal percentage validation rules protecting Scenario Model input ranges (`B9:D10`, `B23:D24` = `0%–50%`; `B25:D26` = `0%–100%`)
- **Zero external links · Zero macros · Auto-recalculate on open (`calcMode = auto`, `fullCalcOnLoad = True`)**
- **Freeze panes & print areas** applied across analytical sheets; gridlines hidden on presentation sheets.

---

## 4. PivotTable & Compatibility Notes

- **PivotTable Status:** **Not included.** `openpyxl` cannot reliably author live native Excel PivotCaches from scratch without risking corruption. Rather than pretending formatted summary tables are PivotTables, this workbook uses **live formula-driven analytical summaries + 19 real Excel Tables** (`Data_*`) so you can insert native PivotTables cleanly in Microsoft Excel anytime with 2 clicks (*Insert → PivotTable*).
- **Lookup Compatibility:** Used **`INDEX/MATCH`** instead of `XLOOKUP` so the interactive seller lookup works seamlessly with **zero `#NAME?` errors** across Excel 2010, 2013, 2016, 2019, 2021, and 365.
- **Currency & Fonts:** Formatted in Brazilian Reais (`"R$ "#,##0.00`), Calibri font, consistent corporate navy/steel/teal/amber/crimson palette.

---

## 5. Scenario Model Assumptions & Cached Outputs (ILLUSTRATIVE ONLY)

> *All scenarios are hypothetical illustrations based on explicit assumptions — NOT forecasts, realized revenue, profit, or causal guarantees.*

### A. Customer Retention Opportunity (`93,358` unique delivered buyers, `2.13%` baseline, `R$ 137.00` merch AOV)
| Output | Low (`+0.25 pp`) | Base (`+0.50 pp`) | High (`+1.00 pp`) |
|---|---:|---:|---:|
| Scenario Repeat Rate | `2.38%` | `2.63%` | `3.13%` |
| Incremental Repeat Buyers | `+233` | `+466` | `+933` |
| **Illustrative Incremental Merch Rev (`R$`)** | **`R$ 31,921`** | **`R$ 63,842`** | **`R$ 127,821`** |
| `% of Core Merch Revenue` | `0.24%` | `0.48%` | `0.97%` |

*(Rounding note: Base case yields `466` incremental buyers vs. `467` in Phase 4 Python because Excel rounds baseline `1,989` and scenario `2,455` separately before subtracting.)*

### B. Delivery SLA Opportunity (`96,184` valid orders, `6.79%` baseline late rate, `62.41%` vs `9.25%` assumed low-review rates)
| Output | Low (`5.50%` late) | Base (`4.50%` late) | High (`3.00%` late) |
|---|---:|---:|---:|
| Avoided Late Orders | `1,241` | `2,203` | `3,645` |
| **Illustrative Avoided Low Reviews (1–2★)** | **`660`** | **`1,171`** | **`1,938`** |

---

## 6. Reconciliation Audit Results (Verified in Microsoft Excel — `10 / 10 PASS`)

| Metric | Population | SQL | Python | Excel | Abs Diff | Status |
|---|---|---:|---:|---:|---:|---|
| Core Merchandise Revenue (`R$`) | `2017-01`–`2018-08`, delivered | `13,181,027.13` | `13,181,027.13` | `13,181,027.13` | `0.00` | **PASS** |
| Core Freight Revenue (`R$`) | `2017-01`–`2018-08`, delivered | `2,192,092.88` | `2,192,092.88` | `2,192,092.88` | `0.00` | **PASS** |
| Core GMV (`R$`) | `2017-01`–`2018-08`, delivered | `15,373,120.01` | `15,373,120.01` | `15,373,120.01` | `0.00` | **PASS** |
| Core Delivered Orders | `2017-01`–`2018-08`, delivered | `96,211` | `96,211` | `96,211` | `0` | **PASS** |
| All-History Merch Revenue (`R$`) | All history, delivered | `13,221,498.11` | `13,221,498.11` | `13,221,498.11` | `0.00` | **PASS** |
| Unique Delivered Customers | All history, delivered | `93,358` | `93,358` | `93,358` | `0` | **PASS** |
| Raw Repeat Buyers (`>=2` orders) | All history, delivered | `2,801` | `2,801` | `2,801` | `0` | **PASS** |
| Raw Repeat Purchase Rate | All history, delivered | `3.00%` | `3.00%` | `3.00%` | `0.0000` | **PASS** |
| Multi-Day Repeat Rate (`>=24h`) | All history, delivered | `2.13%` | `2.13%` | `2.13%` | `0.0000` | **PASS** |
| Core Late Delivery Rate | `2017-01`–`2018-08`, valid | `6.79%` | `6.79%` | `6.79%` | `0.0000` | **PASS** |

---

## 7. Quick Interviewer Walkthrough Guide (2 Minutes)
1. **`Executive Dashboard`**: Review the 8 formula-linked KPI cards, 5 charts, and key takeaways.
2. **`Reconciliation`**: Show `10 / 10 PASS` across SQL, Python, and Excel.
3. **`Delivery Satisfaction`**: Explain the Mann–Whitney U test, delay-bucket cliff, and pre-delivery survey bias.
4. **`Customer Retention`**: Contrast `customer_unique_id` raw (`3.00%`) vs `>=24h` repeat (`2.13%`) and M1–M6 cohort heatmap.
5. **`Seller Category`**: Demonstrate the live `INDEX/MATCH` lookup (default: Top-5 risk seller `7c67e144...`).
6. **`Scenario Model`**: Adjust blue-shaded assumption cells live to watch outputs update automatically.

---

## 8. Limitations
- No native PivotTables (documented above).
- Source dataset excludes COGS, margins, carrier costs, discounts, and clickstream funnel data.
- 24-hour repeat threshold is a sensitivity check, not verified session tracking.
- Observational review comparisons do not establish causation.
