# E-Commerce Growth & Customer Retention Intelligence

An end-to-end **Data Analytics & Business Intelligence** portfolio project analyzing the historical **Olist Brazilian E-Commerce** public dataset (2016–2018) across **Python**, **PostgreSQL**, **Excel**, and **Power BI (`PBIP` / `TMDL` / `PBIR`)**.

> **Portfolio Focus:** Built for entry-level Data Analyst roles (IBM, Deloitte, Infosys, Accenture, and similar analytics teams) with emphasis on **data quality auditing**, **join-safe relational modeling**, **statistical rigor**, **cross-tool reconciliation**, and **honest analytical limitations**.

---

## Executive Summary

E-commerce marketplaces often mistake raw order volume for sustainable growth, overlook silent SQL join multiplication, or confuse correlation with causation. This project builds a reproducible, audited analytics pipeline that answers six core business questions:

1. **Revenue & Growth:** How did merchandise revenue, GMV, order volume, and AOV evolve across the 20 complete operating months (`2017-01` to `2018-08`)?
2. **Customer Retention:** How frequently do real people (`customer_unique_id`) repurchase—and how much changes when separating `<24h` repeat orders from multi-day (`>=24h`) repeats?
3. **Delivery Reliability:** Where are the sharpest regional and seasonal SLA bottlenecks?
4. **Customer Satisfaction:** How strongly are late deliveries associated with lower ratings—and how does survey timing bias affect interpretation?
5. **Seller & Category Concentration:** How heavily does revenue depend on a small tier of sellers and categories?
6. **Actionable Decisions:** What evidence-based experiments and operational actions are justified *without* inventing margins, costs, or causal claims?

---

## Visual Preview (Actual Generated Analysis Charts)

> *Power BI Desktop and Excel interactive dashboard screenshots are **not yet committed** (see [docs/screenshot_guide.md](docs/screenshot_guide.md) for exact capture instructions). Below are actual verified charts exported directly by the Python pipeline (`analysis/outputs/charts/`).*

| Monthly Cohort Retention (`M1–M6`) | Delivery Delay vs. Review Score | Seller Late Dispatch vs. Rating |
|---|---|---|
| ![Cohort Retention Heatmap](analysis/outputs/charts/07_cohort_retention_heatmap.png) | ![Review Score by Delay Bucket](analysis/outputs/charts/13_review_score_by_delay_bucket.png) | ![Seller Performance Scatter](analysis/outputs/charts/21_seller_performance_scatter.png) |

---

## Technology Stack

| Layer | Tools & Libraries Actually Used |
|---|---|
| **Data Audit & Cleaning** | Python (`3.14`), `pandas`, `numpy` (stdlib `hashlib`, `unicodedata`, `re`) |
| **Database & Warehouse** | **PostgreSQL 18.6** (`staging`, `warehouse`, `analytics` schemas), SQL (CTEs, window functions, `COPY`) |
| **Statistical Analysis & Viz** | `scipy` (Mann–Whitney U, two-proportion z-test, Spearman), `matplotlib`, `seaborn`, `SQLAlchemy`, `psycopg`, `python-dotenv` |
| **Executive Spreadsheet** | Microsoft Excel (`.xlsx`), `openpyxl` (**1,195 live formulas**, 13 charts, 19 Excel Tables, Data Validation, Conditional Formatting) |
| **Interactive BI** | **Power BI Desktop (`2.161.851.0`)**, `PBIP` (`TMDL` + `PBIR`), **62 DAX measures**, Power Query (`M`) |
| **Validation & Version Control** | `jsonschema` (Microsoft PBIR JSON schemas), Git |

---

## Dataset

- **Source:** [Brazilian E-Commerce Public Dataset by Olist (Kaggle)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
- **Scope:** Historical orders from **September 2016 – October 2018** (*does **not** represent current Brazilian e-commerce conditions*).
- **Primary Complete-Month Window:** **January 2017 – August 2018** (`20` full months; `is_core_window = TRUE`). Edge months (`2016-09`–`2016-12`, `2018-09`–`2018-10`) remain stored in the database for completeness.
- **Data Privacy / Git Policy:** Raw and processed CSV files (~193 MB) are **excluded** from this repository via `.gitignore`. Place the 9 downloaded CSVs inside `data/raw/`:
  - `olist_customers_dataset.csv`
  - `olist_geolocation_dataset.csv`
  - `olist_orders_dataset.csv`
  - `olist_order_items_dataset.csv`
  - `olist_order_payments_dataset.csv`
  - `olist_order_reviews_dataset.csv`
  - `olist_products_dataset.csv`
  - `olist_sellers_dataset.csv`
  - `product_category_name_translation.csv`

---

## End-to-End Architecture

```mermaid
flowchart LR
    RAW["data/raw/\n9 Olist CSVs\n(local only)"] --> CLN["scripts/02_data_cleaning.py\nPython Cleaning &\n28 Validation Checks"]
    CLN --> PROC["data/processed/\n9 Clean CSVs\n(local only)"]
    PROC --> STG["PostgreSQL: staging\n9 Typed Landing Tables\n(COPY)"]
    STG --> WH["PostgreSQL: warehouse\n5 Dimensions + 4 Facts\n(Star Schema)"]
    WH --> AN["PostgreSQL: analytics\n9 Pre-Aggregated Views"]
    AN --> PY["analysis/run_all.py\n21 Charts + 21 CSVs\n(SciPy Stats)"]
    PY --> XL["Excel Executive Workbook\n1,195 Formulas · 13 Charts\n10/10 Audit PASS"]
    WH --> PBI["Power BI PBIP\n7 Pages · 88 Visuals\n62 DAX Measures"]
    AN --> PBI
```

---

## Key Verified Findings

*(Core-window and all-history populations are explicitly separated below.)*

### Core Window (`2017-01` to `2018-08`, Delivered Orders)
- **Delivered Orders:** **`96,211`** | **Unique Customers (`customer_unique_id`):** **`93,104`**
- **Merchandise Revenue (`price` only):** **`R$ 13,181,027.13`** | **Freight:** **`R$ 2,192,092.88`** | **GMV (`price + freight`):** **`R$ 15,373,120.01`**
- **Merchandise AOV:** **`R$ 137.00`** *(GMV AOV: `R$ 159.79`)*
- **Peak Month:** **November 2017** (`7,289` orders, `R$ 987,765.37` merch revenue, `+52.37%` MoM)
- **Late Delivery Rate:** **`6.79%`** (`6,531 / 96,184` valid timelines; `93.21%` on time; spiked to `18.96%` in March 2018)
- **Average Review Score:** **`4.16`★** (`12.80%` rated 1–2★)
- **Late vs. On-Time Reviews *(observational, non-causal)*:** On-Time averages **`4.29`★** (`9.25%` 1–2★) vs. Late **`2.27`★** (`62.41%` 1–2★; Mann–Whitney U `p < 1e-300`, `r_rb = -0.6381`). **Critical survey bias:** `83.6%` of late-order reviews (`5,357 / 6,406`)—and `100%` of `15+` day late orders—were sent *before* delivery arrived.

### All Delivered History (`2016-09` to `2018-08`)
- **Unique Delivered Customers:** **`93,358`** | **One-Time Buyers:** **`90,557` (`97.00%`)**
- **Raw Repeat Buyers (`>= 2` orders):** **`2,801` (`3.00%`)**
- **Multi-Day Repeat Buyers (`>= 24h` gap):** **`1,991` (`2.13%`)** | *Sub-24h-only repeat: `810` (`0.87%`)*
- **Seller Concentration (Pareto):** **Top 5% of sellers (`149 / 2,970`) generate `53.06%`** of delivered merchandise revenue (`Top 1%` = `25.92%`, `Top 20%` = `82.29%`).

See [docs/business_insights.md](docs/business_insights.md) for full details and prioritized recommendations.

---

## Data Model & Analytical Methodology

- **Star-Schema Warehouse (`warehouse`):** 5 dimensions (`dim_date`, `dim_customer`, `dim_product`, `dim_seller`, `dim_geography`) + 4 grain-separated fact tables (`fact_orders`, `fact_order_items`, `fact_payments`, `fact_reviews`).
- **Preventing Double-Counting:** Child fact tables (`items`, `payments`, `reviews`) are pre-aggregated independently to `order_id` before joining to `fact_orders` in `analytics.vw_order_summary` (naive joins inflate `price` by `+R$ 617k` and `payment_value` by `+R$ 4.30M`!).
- **Customer Identity:** `customer_id` is 1:1 with `order_id` (`0%` repeat!). All retention metrics use **`customer_unique_id`**.
- **Detailed Docs:** [docs/data_model.md](docs/data_model.md) · [docs/methodology.md](docs/methodology.md) · [docs/data_dictionary.md](docs/data_dictionary.md)

---

## Power BI Dashboard (7 Pages · 88 Visuals · 62 DAX Measures)

File: [`powerbi/E-Commerce_Growth_Intelligence.pbip`](powerbi/E-Commerce_Growth_Intelligence.pbip)

1. **`1. Executive Overview`** — KPI cards (`R$ 13.18M`, `R$ 15.37M`, `96,211`, `93,104`, `3.00%`, `6.79%`), Top 10 categories, trends, dropdown slicers.
2. **`2. Revenue & Growth`** — Merchandise vs GMV, MoM/YoY growth (guarded against incomplete 2016), AOV, weekday seasonality.
3. **`3. Customer & Retention`** — All-history repeat vs `>=24h` sensitivity, cohort matrix (`M0–M6`, guarded totals), caveat disclosures.
4. **`4. Delivery & Satisfaction`** — SLA trends, delay buckets, state disparities, pre-delivery survey bias visibility.
5. **`5. Seller & Category`** — Seller concentration, category SLA vs rating, interactive Seller Leaderboard.
6. **`6. Recommendations`** — 5 evidence-based initiatives + clearly labeled illustrative scenarios.
7. **`7. Reconciliation & Audit`** — 10 live full-precision **`Actual | Expected | PASS/FAIL`** DAX cards.

---

## Cross-Layer Reconciliation Summary

| Tool | Verification Status | Notes |
|---|---|---|
| **PostgreSQL (SQL)** | **30 / 30 PASS** | Staging counts, PK/FK, ZIP leading zeros, financial reconciliation |
| **Python (Phase 4)** | **PASS** | Matches SQL to the cent (`R$ 13,181,027.13` core merch) |
| **Excel (Phase 5)** | **10 / 10 PASS** | Recalculated live in Microsoft Excel (`0` errors / `1,195` formulas) |
| **Power BI (Phase 6.1)** | **10 / 10 PASS (User Verified)** | User visually verified Executive Overview & all 10 live Page 7 audit cards |

---

## Quick Reproduction (Windows PowerShell)

Full guide: [docs/reproduction_guide.md](docs/reproduction_guide.md)

```powershell
git clone <your-repo-url>
cd ecommerce-growth-retention-intelligence
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # edit locally with your PostgreSQL password
# Place the 9 Olist CSV files in data/raw/
python scripts/01_data_audit.py
python scripts/02_data_cleaning.py
python scripts/03_load_postgres.py --run-analysis
python analysis/run_all.py
python scripts/04_build_excel_workbook.py
python scripts/05_build_powerbi_pbip.py
# Open powerbi\E-Commerce_Growth_Intelligence.pbip in Power BI Desktop & click Refresh
```

---

## Repository Structure

```text
ecommerce-growth-retention-intelligence/
├── analysis/             # Phase 4 Python scripts, utils, 21 charts, 21 CSV tables
├── assets/screenshots/   # Ready for your Power BI & Excel screenshots
├── data/                 # Empty tracked placeholders (.gitkeep); CSVs excluded
├── docs/                 # Portfolio methodology, data model, insights, limits, guides
├── excel/                # Formula-driven executive workbook (.xlsx)
├── powerbi/              # Official PBIP (TMDL + PBIR) + DAX/PQ/Model docs
├── reports/              # Phase-by-phase technical audit & summary reports (01–11)
├── scripts/              # Audit, cleaning, Postgres loader, Excel & PBIP builders
├── sql/                  # 3-schema DDL, warehouse build, 9 views, 24 queries, checks
├── .env.example          # Safe credential template (no secrets)
├── .gitignore            # Excludes .env, data CSVs, caches, local Power BI state
├── requirements.txt      # Tested Python dependencies
└── README.md
```

---

## Key Limitations

- Historical Brazilian dataset (`2016–2018`); **not** current market performance.
- **No COGS, carrier costs, taxes, commissions, or ad spend** — cannot measure profit or ROI.
- **No discount/promo codes or clickstream funnel** — `voucher` is only a payment method.
- **Low repeat rate (`2.13%` multi-day)** and short 20-month window prevent reliable predictive CLV or true churn definitions.
- **Observational data only** — late delivery correlations do **not** prove causation.
- Static insight textboxes on Power BI Pages 1, 3, and 6 do **not** change dynamically with slicers.
- Excel uses formula-driven summaries + 19 real Excel Tables (no native PivotTables).
- Power BI Pages 2–6 and all interactive cross-filter combinations have not yet been independently visually verified beyond Pages 1 and 7.

*Transparency Note: Built with iterative AI-assisted engineering mentorship; every metric, SQL query, statistical test, Excel formula, and Power BI check was verified against actual data.*
## Power BI Dashboard Preview

### 1. Executive Overview

![Executive Overview](assets/screenshots/01_executive_overview.png)

### 2. Revenue & Growth

![Revenue and Growth](assets/screenshots/02_revenue_growth.png)

### 3. Customer Retention

![Customer Retention](assets/screenshots/03_customer_retention.png)

### 4. Delivery Performance

![Delivery Performance](assets/screenshots/04_delivery_performance.png)

### 5. Seller & Category Performance

![Seller and Category Performance](assets/screenshots/05_seller_category.png) 