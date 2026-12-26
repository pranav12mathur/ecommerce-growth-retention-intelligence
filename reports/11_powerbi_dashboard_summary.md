# 11 — Power BI Intelligence Dashboard Summary

> **Phase:** 6 — Power BI Project (`PBIP` + `TMDL` + `PBIR`)  
> **Primary Deliverable:** [`powerbi/E-Commerce_Growth_Intelligence.pbip`](../powerbi/E-Commerce_Growth_Intelligence.pbip)  
> **Native Format:** **PBIP** (Power BI Project with **TMDL** Semantic Model + **PBIR** Enhanced Report Format v2.0.0)  
> **Generator Script:** [`scripts/05_build_powerbi_pbip.py`](../scripts/05_build_powerbi_pbip.py)  
> **Power BI Desktop Version:** `2.161.851.0` (Microsoft Store App, built-in `Npgsql` PostgreSQL driver)  
> **Connection Mode:** **Import** (`PostgreSQL.Database(PgServer, PgDatabase)` — zero passwords stored)

---

## 1. Status Separation (Strict Honesty Audit)

### Implemented
- Full **PBIP project** (`E-Commerce_Growth_Intelligence.pbip`, `.SemanticModel`, `.Report`).
- **12 Semantic Model tables:** `_Measures`, `dim_date`, `dim_customer`, `dim_product`, `dim_seller`, `dim_geography`, `fact_orders` (with 5 SLA calculated columns), `fact_order_items`, `fact_payments`, `fact_reviews` (free-text blobs pruned), `vw_customer_metrics`, `vw_customer_retention`.
- **8 relationships** (`7` active single-direction `1:*` star-schema joins, `1` inactive `dim_geography -> dim_customer` lookup; **0** M:M, **0** ambiguous paths).
- **51 DAX measures** organized across **6 Display Folders** (`01 Executive`, `02 Revenue & Growth`, `03 Customer & Retention`, `04 Delivery & Satisfaction`, `05 Seller & Category`, `06 Validation`).
- **6 report pages (16:9, `1280×720`)** with **75 visuals** and custom corporate theme (`OlistExecutiveNavy`).
- **Parameterized Power Query M** (`PgServer = "localhost:5432"`, `PgDatabase = "ecommerce_analytics"`).
- Complete documentation in [`powerbi/`](../powerbi/): `dax_measures.md`, `power_query_reference.md`, `data_model.md`, `dashboard_design.md`, `reconciliation.md`.

### Validated
- **88 / 88 JSON / PBIP / PBIR / PBISM files** parsed cleanly with **0 errors**.
- **75 / 75 visual definitions** cross-checked against actual TMDL table columns and `_Measures`: **0 broken field references**.
- **0 hardcoded passwords** anywhere under `powerbi/`.
- **PostgreSQL live SQL targets verified** before building (`96,211` delivered orders, `R$ 13,181,027.13` merch revenue, `R$ 2,192,092.88` freight, `R$ 15,373,120.01` GMV, `93,358` all-history unique buyers, `2,801` raw repeat, `1,991` multi-day repeat, `6.79%` late rate, `4.16` avg review, `12.80%` low-review share).
- **Power BI Desktop launch check:** `PBIDesktop.exe` launched with the `.pbip`, loaded its Analysis Services engine (`msmdsrv.exe`, `586 MB`), and stayed `Responding=True` (`574.8 MB`).

### Partially Implemented
- **Interactivity:** Date/State/Category/Pre-Delivery Review slicers, cross-filtering, and formatted report layout are configured in PBIR. Custom drill-through pages, tooltips, bookmarks/reset buttons, and page-navigation buttons are **not yet wired** (easy 5-minute polish inside Power BI Desktop UI).

### Not Implemented / Pending Your First Interactive Open
- **First credentialed data Refresh** (PostgreSQL password must be entered once in Power BI Desktop's Windows Credential Store prompt).
- **Live VertiPaq DAX reconciliation** (Power BI column in `powerbi/reconciliation.md` is honestly marked *Pending 1st Refresh*).
- **Actual rendered page screenshots** in `powerbi/screenshots/` (no automated GUI screenshot capture available in this shell).
- **Optional `.pbix` export** (*File → Save as → `.pbix`* inside Power BI Desktop after Refresh, for employers preferring a single-file binary).
- **Model size & refresh duration metrics** (only measurable after first Import refresh).

### Blocked (Tooling / Environment Limits)
- **Cannot fabricate binary `.pbix`:** Binary Analysis Services VertiPaq stream is undocumented; PBIP (TMDL + PBIR) is Microsoft's official open equivalent.
- **No headless GUI/credentialed refresh CLI:** Power BI Desktop requires interactive credential entry once and visual inspection in the desktop window.

---

## 2. Exact Deliverable Paths

- [`powerbi/E-Commerce_Growth_Intelligence.pbip`](../powerbi/E-Commerce_Growth_Intelligence.pbip)
- [`powerbi/dax_measures.md`](../powerbi/dax_measures.md)
- [`powerbi/power_query_reference.md`](../powerbi/power_query_reference.md)
- [`powerbi/data_model.md`](../powerbi/data_model.md)
- [`powerbi/dashboard_design.md`](../powerbi/dashboard_design.md)
- [`powerbi/reconciliation.md`](../powerbi/reconciliation.md)
- [`scripts/05_build_powerbi_pbip.py`](../scripts/05_build_powerbi_pbip.py)
- `powerbi/screenshots/` *(folder created; empty until you export/capture rendered pages)*

---

## 3. Exact Steps for You to Complete the Final Interactive Check

1. Check the **Power BI Desktop** window that was launched (or double-click `powerbi\E-Commerce_Growth_Intelligence.pbip`).
2. If prompted for PostgreSQL credentials, choose **Database**, enter username `postgres` and your local password (from your `.env`), and click **Connect**.
3. Click **Refresh** on the Home ribbon to load all 12 Import tables from `ecommerce_analytics`.
4. Verify the 4 measures in **`_Measures → 06 Validation`** (`GMV Check Diff = 0.00`, `Core Delivered Orders Check = 0`, `Core Revenue Check = 0.00`, `All-History Customer Check = 0`) with `dim_date[is_core_window] = TRUE` applied where noted.
5. Inspect all **6 pages**, adjust visual spacing/labels/slicer defaults as desired (e.g., set `dim_date[is_core_window] = TRUE` as a report-level filter or page filter on Pages 1, 2, 4), and save screenshots into `powerbi/screenshots/`.
6. *(Optional)* Click **File → Save a copy → Power BI file (`.pbix`)** to keep a portable single-file `.pbix` alongside the Git-friendly `.pbip`.

## 4. Reproduce From Scratch
```powershell
python scripts/05_build_powerbi_pbip.py
```

---

## 5. PBIP Loading Issue — Diagnosis & Schema Fix (Updated)

- **Reported Symptom:** Original `E-Commerce_Growth_Intelligence.pbip` hung on Power BI Desktop's splash/loading screen, while Power BI Desktop opened normally by itself.
- **Backup Location (original untouched copy):** *Local pre-fix scratch backup retained outside this repository.*
- **Root Causes Identified (objectively verified against Microsoft's live JSON schemas via `jsonschema 4.26.0`):**
  1. **`report.json` failed `report/1.2.0/schema.json`:** Missing required field **`layoutOptimization`** (`BACKUP: [FAIL] report.json`).
  2. **`report.json` missing `resourcePackages`:** Referenced `SharedResources/CY24SU10` and `RegisteredResources/ecommerce_theme.json` without registering either in `resourcePackages`.
  3. **`reportVersionAtImport` type mismatch:** Passed string `"5.59"` instead of the PBIR `2.0.0` / `report/3.0.0` object `{"visual": "2.0.0", "page": "2.0.0", "report": "3.0.0"}`.
  4. **Mixed PBIR schema versions:** `version.json` declared `"2.0.0"`, while `definition.pbir` used `1.0.0`, `report.json` used `1.2.0`, `page.json` used `1.3.0`, and `visual.json` used `1.5.0`.
  5. **TMDL hygiene:** Cleaned mixed tabs + 4 spaces inside M partition blocks (`tables/*.tmdl`) and added `cultures/en-US.tmdl` referenced by `model.tmdl`.
- **Files Changed:**
  - Updated [`scripts/05_build_powerbi_pbip.py`](../scripts/05_build_powerbi_pbip.py) and regenerated `powerbi/E-Commerce_Growth_Intelligence.pbip` (`definition.pbir`, `report.json`, all 6 `page.json`, all 75 `visual.json`, `model.tmdl`, `cultures/en-US.tmdl`, all 12 `tables/*.tmdl`).
- **Verification Results (After Fix):**
  - **Microsoft JSON Schema (`jsonschema 4.26.0`):** **BACKUP `report.json` = FAIL** → **FIXED `pbip`, `pbism`, `pbir`, `version.json`, `report.json`, `pages.json`, `page.json`, and all tested visual types (`textbox`, `slicer`, `card`, `lineChart`, `clusteredColumnChart`, `matrix`, `tableEx`) = PASS (0 errors).**
  - **Structural Audit:** `88/88` JSON files valid, `0` broken field references across `75` visuals, `12` TMDL tables, `51` DAX measures, `0` hardcoded passwords.
- **Explicit GUI Verification Limitation:** From this non-interactive shell, Power BI Desktop Store app reports an empty `MainWindowTitle` even for an already-open healthy blank Power BI window. Therefore, **I cannot claim the desktop splash screen completed visually until you double-click and inspect the corrected file.** Credentials and PostgreSQL refresh remain interactive.

---

## 6. Final Reconciliation & Readability Fix (After User's First Successful Load)

- **Backup before final fixes:** *Local pre-fix scratch backup retained outside this repository.*
- **User Confirmed Working:** PBIP opened in Power BI Desktop, connected to PostgreSQL `localhost`, credentials entered, changes applied, all 6 pages loaded real data.
- **Exact Root Cause of BOTH Discrepancies (Proven in PostgreSQL):**
  - **No `dim_date[is_core_window] = true` filter** was applied in `report.json` `filterConfig`, so Power BI showed **ALL HISTORY** (`2016-09`–`2018-10`):
    - **2016 months appeared** in monthly trend charts.
    - **Late Delivery Rate showed `6.77%`** because all-history valid orders = `6,534 / 96,447 = 6.7747%` (`6.77%`), vs. core window (`2017-01`–`2018-08`) = **`6,531 / 96,184 = 6.7901%` (`6.79%`)**!
- **Fixes Applied in [`scripts/05_build_powerbi_pbip.py`](../scripts/05_build_powerbi_pbip.py) & Regenerated PBIP:**
  1. Added report-level `filterConfig` in `report.json` (`dim_date[is_core_window] = true`).
  2. Set `labelDisplayUnits = 1D` and tuned `fontSize` (`16pt` currency / `18–20pt` counts & rates) + integer BRL format (`"R$" #,##0`) on KPI cards so `96,211`, `R$ 13,181,027`, `R$ 15,373,120`, `93,104`, `3.00%`, and `6.79%` display **without truncation**.
  3. Upgraded `YoY Revenue Growth %` guard to `PrevStart >= DATE(2017, 1, 1)` so incomplete `2016-10` is never used as a YoY baseline.
  4. Added **`Unique Customers (All History)`** (total **52 DAX measures**) to clearly separate core (`93,104`) vs. all-history (`93,358`) buyer populations on Page 3.
  5. Upgraded `fact_orders[actual_delivery_days]` to `DATEDIFF(..., SECOND) / 86400.0` for exact SQL precision.
  6. Filtered Page 1's `p1_ch_del` visual cleanly to `delivery_status IN ('On Time', 'Late')` and updated Page 1's insight box.
- **Validation Status:** **4/4** edited PBIR JSON files passed Microsoft's official live JSON schemas (`report.json`, `p1_c1`, `p1_c2`, `p1_ch_del`), **88/88** JSON files valid, **75/75** visual refs valid, **0** hardcoded passwords.
- **Exact Next Step (Manual Verification):** Close the currently open Power BI Desktop instance **without saving** (so it doesn't overwrite our updated PBIP!), reopen `powerbi\E-Commerce_Growth_Intelligence.pbip`, click **Refresh** if prompted, and confirm:
  - Charts start at **`2017-01`** (no `2016` months)
  - Cards read cleanly: **`96,211`**, **`R$ 13,181,027`**, **`R$ 15,373,120`**, **`93,104`**, **`3.00%`**, **`6.79%`**!

---

## 7. Phase 6.1 — Final Quality Audit (Targeted Polish & Live Audit Page)

- **User Visually Verified Prior Open (Executive Overview):** `96,211` orders, `R$ 13,181,027` merch rev, `R$ 15,373,120` GMV, `93,104` core unique customers, `3.00%` repeat rate, `6.79%` late rate, `Jan 2017 – Aug 2018` window active.
- **Backup before Phase 6.1 edits:** *Local pre-edit scratch backup retained outside this repository.*
- **Issues Found & Fixed:**
  1. **6 minor 4px title/subtitle overlaps** (`y=14, h=38` vs `y=48`) across Pages 1–6 → adjusted title `y=12, h=34` → **`0` overlaps, `0` out-of-bounds** across all 7 pages.
  2. **Executive category chart (`p1_ch_cat`)** showed all 74 categories unsorted → added **Top 10 `TopN` filter + descending sort** on `[Merchandise Revenue]`.
  3. **Slicer usability:** Converted header slicers across all pages to **`Dropdown` mode** (no tiny vertical scrollbars inside 56px headers).
  4. **Executive currency card formatting:** Updated headline revenue/GMV cards to **`R$ 13.18M` / `R$ 15.37M`** (`labelDisplayUnits = 1000000D`, `labelPrecision = 2D`), keeping exact `.00` precision on Page 7.
  5. **Static insight disclosures:** Explicitly marked static textboxes on Pages 1, 3, and 6 as historical snapshots that do **not** update dynamically with slicers.
  6. **DAX fix (`Cohort Retention %`):** Guarded with `HASONEVALUE(vw_customer_retention[month_number])` so matrix totals do not double-count `cohort_size`.
  7. **DAX validation checks hardened:** Applied `REMOVEFILTERS(dim_date), dim_date[is_core_window] = TRUE()` on core validation measures and added **10 live `Actual | Expected | PASS/FAIL` audit cards** on **new Page 7 (`7. Reconciliation & Audit`)**.
- **Updated Project Totals:** **7 pages** · **88 visuals** · **62 DAX measures** · **12 tables** · **102/102 JSON files valid** · **88/88 visual refs valid** · **0 overlaps / 0 out-of-bounds / 0 hardcoded passwords**.
- **Verification Split:**
  - *Automated:* JSON syntax, Microsoft live JSON schemas (`5/5` edited files PASS), layout bounds (`0` overlaps/`0` OOB), field refs (`0` broken).
  - *Interactive (User-Verified Post-Reopen):* The user reopened `powerbi\E-Commerce_Growth_Intelligence.pbip` and visually verified **Page 1 (`1. Executive Overview`)** and **Page 7 (`7. Reconciliation & Audit` — all 10 live `PASS` checks confirmed)**. Pages 2–6 and all interactive cross-filter/slicer combinations have not yet been independently visually verified.



