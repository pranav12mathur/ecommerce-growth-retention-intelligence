# Reproduction Guide (Windows PowerShell)

Exact steps to reproduce every deliverable from scratch on Windows using **Python 3.11+**, **PostgreSQL 14+**, **Microsoft Excel**, and **Power BI Desktop (`PBIP`)**.

---

## 1. Prerequisites

| Tool | Tested Version | Notes |
|---|---|---|
| **Python** | `3.14.6` | Must be available on `PATH` as `python` |
| **PostgreSQL** | `18.6` (`localhost:5432`) | Running service (`postgresql-x64-18` or equivalent) |
| **Microsoft Excel** | `Office16` (optional to rebuild; required to view/recalculate live formulas) | `.xlsx` already ships pre-recalculated with cached values |
| **Power BI Desktop** | `2.161.851.0` | Required to open/refresh `.pbip` (`PBIR 2.0` / `TMDL` support) |
| **Git** | `2.45.1` | For cloning/version control |

---

## 2. Clone Repository & Setup Virtual Environment

```powershell
git clone <your-repo-url>
cd ecommerce-growth-retention-intelligence

python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

*(Note: In Windows PowerShell 5.1, use `;` rather than `&&` if chaining commands.)*

---

## 3. Download the Public Olist Dataset

1. Download the [Brazilian E-Commerce Public Dataset by Olist (Kaggle)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).
2. Extract all **9 CSV files** directly into `data/raw/`:
   - `olist_customers_dataset.csv`
   - `olist_geolocation_dataset.csv`
   - `olist_orders_dataset.csv`
   - `olist_order_items_dataset.csv`
   - `olist_order_payments_dataset.csv`
   - `olist_order_reviews_dataset.csv`
   - `olist_products_dataset.csv`
   - `olist_sellers_dataset.csv`
   - `product_category_name_translation.csv`

Do **not** modify these raw files — `scripts/02_data_cleaning.py` verifies raw integrity via SHA-256 checksums.

---

## 4. Configure Environment Variables (`.env`)

```powershell
Copy-Item .env.example .env
```

Edit `.env` locally with your PostgreSQL credentials (never commit `.env`):

```ini
PGHOST=localhost
PGPORT=5432
PGDATABASE=ecommerce_analytics
PGUSER=postgres
PGPASSWORD=<your-local-password>
```

---

## 5. Run the End-to-End Pipeline (From Repository Root)

Every script below accepts execution directly from the repository root with zero hardcoded personal paths.

### Step A — Phase 1 Data Audit (optional read-only check)
```powershell
python scripts/01_data_audit.py
```

### Step B — Phase 2 Data Cleaning & Validation
```powershell
python scripts/02_data_cleaning.py
```
Outputs 9 typed CSVs into `data/processed/` and runs 28 automated validation checks (raw SHA-256 integrity, PK uniqueness, leading-zero ZIP codes, financial consistency).

### Step C — Phase 3 PostgreSQL Warehouse Load & SQL Analysis
```powershell
python scripts/03_load_postgres.py --run-analysis
```
- Creates `ecommerce_analytics` database if missing.
- Executes `sql/01_create_schemas.sql` through `sql/05_create_analytics_views.sql` and loads all 9 cleaned CSVs via PostgreSQL `COPY`.
- Runs `sql/07_validation_queries.sql` (30 checks) and optional `--run-analysis` executes `sql/06_business_analysis.sql` (24 queries).
- Optional flag: `--output-analysis <path>` writes query output to a file.

### Step D — Phase 4 Python Exploratory & Statistical Analysis
```powershell
python analysis/run_all.py
```
Executes all 5 analysis scripts in order (`01_revenue_growth_analysis.py` through `05_business_recommendations.py`), regenerating all **21 PNG charts** (`analysis/outputs/charts/`) and **21 CSV summary tables** (`analysis/outputs/tables/`).

Each analysis script can also be executed standalone, e.g.:
```powershell
python analysis/03_delivery_satisfaction_analysis.py
```

### Step E — Phase 5 Executive Excel Workbook
```powershell
python scripts/04_build_excel_workbook.py
```
Generates `excel/E-Commerce_Executive_Analytics.xlsx` (15 sheets, 1,195 formulas, 13 charts, 19 Excel Tables). Open in Microsoft Excel to recalculate dynamically (`calcMode = auto`, `fullCalcOnLoad = True`).

### Step F — Phase 6 Power BI `PBIP` Project
```powershell
python scripts/05_build_powerbi_pbip.py
```
Regenerates the valid `PBIR 2.0` + `TMDL` project at `powerbi/E-Commerce_Growth_Intelligence.pbip`.

To open & refresh in Power BI Desktop:
1. Double-click `powerbi\E-Commerce_Growth_Intelligence.pbip`.
2. Enter your local PostgreSQL credentials when prompted (`localhost:5432`, database `ecommerce_analytics`).
3. If prompted for local unencrypted connection warning, accept for local development only.
4. Click **Refresh** on the Home ribbon.
5. Check Page **`7. Reconciliation & Audit`** — confirm all 10 live cards show **`PASS`**.

---

## 6. Quick Verification Checklist

- `data/processed/` contains 9 cleaned CSVs.
- PostgreSQL `ecommerce_analytics` has schemas `staging` (9 tables), `warehouse` (9 tables), and `analytics` (9 views).
- `analysis/outputs/charts/` has 21 PNG files; `analysis/outputs/tables/` has 21 CSV files.
- `excel/E-Commerce_Executive_Analytics.xlsx` opens cleanly with zero `#REF!`, `#DIV/0!`, `#VALUE!`, or `#NAME?` errors.
- Power BI Page 7 displays `10 / 10 PASS`.

---

## 7. Troubleshooting

- **`psycopg` connection refused:** Confirm PostgreSQL Windows service is running (`Get-Service postgresql*`).
- **PowerShell script execution blocked for `.venv`:** Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or invoke `.venv\Scripts\python.exe` directly.
- **Power BI asks for PostgreSQL Npgsql provider:** Modern Power BI Desktop includes the built-in PostgreSQL connector; if missing, update Power BI Desktop or install the matching Npgsql driver per Microsoft documentation.
- **Missing `.env` variables:** Verify `.env` exists in the repository root and matches `.env.example` keys exactly.
