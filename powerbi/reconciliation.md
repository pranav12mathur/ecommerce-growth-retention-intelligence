# Power BI — Cross-Layer Reconciliation Table (Phase 6.1)

> **Distinction:**
> - **SQL, Python, Excel:** Fully executed and reconciled (`10 / 10 PASS`).
> - **Power BI Executive Overview (Prior User Visual Check):** **6 / 6 headline KPIs visually confirmed by user** (`96,211`, `R$13,181,027`, `R$15,373,120`, `93,104`, `3.00%`, `6.79%`).
> - **Power BI Page 7 (`7. Reconciliation & Audit`):** Newly added with **10 live full-precision `PASS`/`FAIL` DAX cards** — marked *Pending reopen* until you inspect Page 7 live in Power BI Desktop!

| # | KPI | Window / Population | PostgreSQL | Python | Excel | PBI User-Verified (Prior Open) | PBI Page 7 Live Audit |
|---:|---|---|---:|---:|---:|---|---|
| 1 | Delivered Orders | Core `2017-01`–`2018-08` | `96,211` | `96,211` | `96,211` | **`96,211` ✓** | Pending reopen (`Audit Delivered Orders (Core)`) |
| 2 | Merchandise Revenue (`R$`) | Core `2017-01`–`2018-08` | `13,181,027.13` | `13,181,027.13` | `13,181,027.13` | **`R$13,181,027` ✓** | Pending reopen (`Audit Merch Revenue (Core)`) |
| 3 | Freight Revenue (`R$`) | Core `2017-01`–`2018-08` | `2,192,092.88` | `2,192,092.88` | `2,192,092.88` | — | Pending reopen (`Audit Freight Revenue (Core)`) |
| 4 | GMV (`R$`) | Core `2017-01`–`2018-08` | `15,373,120.01` | `15,373,120.01` | `15,373,120.01` | **`R$15,373,120` ✓** | Pending reopen (`Audit GMV (Core)`) |
| 5 | Unique Customers — Core | Core `2017-01`–`2018-08` | `93,104` | `93,104` | — | **`93,104` ✓** | Pending reopen (`Audit Unique Customers (Core)`) |
| 6 | Unique Customers — All Hist. | All delivered history | `93,358` | `93,358` | `93,358` | — | Pending reopen (`Audit Unique Customers (All Hist.)`) |
| 7 | Repeat Buyers — All Hist. | All delivered history | `2,801` | `2,801` | `2,801` | — | Pending reopen (`Audit Repeat Buyers (All Hist.)`) |
| 8 | Repeat Rate — All Hist. | All delivered history | `3.00%` | `3.00%` | `3.00%` | **`3.00%` ✓** | Pending reopen (`Audit Repeat Rate (All Hist.)`) |
| 9 | Late Delivery Rate | Core valid (`n=96,184`) | `6.7901%` | `6.79%` | `6.79%` | **`6.79%` ✓** | Pending reopen (`Audit Late Delivery Rate (Core)`) |
| 10 | Avg Review Score | Core delivered | `4.16` | `4.16` | `4.16` | — | Pending reopen (`Audit Avg Review Score (Core)`) |

**Root Cause of Earlier `6.77%`:** Unfiltered all-history (`6,534 / 96,447 = 6.7747%`) vs. core window (`6,531 / 96,184 = 6.7901%`). Resolved via report-level `dim_date[is_core_window] = true`.
