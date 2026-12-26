"""
Phase 3: PostgreSQL Database Loader & Pipeline Runner
-----------------------------------------------------
Loads all 9 cleaned CSV files from data/processed/ into PostgreSQL
and executes the SQL scripts in dependency order.

Credentials are read from environment variables or a local `.env` file
(never hardcoded in code). Copy `.env.example` to `.env` first.

Uses PostgreSQL's native `psql` CLI (`\\copy`) so no extra Python DB
driver installation is required.

Usage (from project root):
    python scripts/03_load_postgres.py
    python scripts/03_load_postgres.py --run-analysis
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
SQL_DIR = ROOT_DIR / "sql"

# Map staging table -> cleaned CSV file name
STAGING_LOAD_MAP = [
    ("staging.customers", "customers_clean.csv"),
    ("staging.geolocation", "geolocation_clean.csv"),
    ("staging.orders", "orders_clean.csv"),
    ("staging.order_items", "order_items_clean.csv"),
    ("staging.order_payments", "order_payments_clean.csv"),
    ("staging.order_reviews", "order_reviews_clean.csv"),
    ("staging.products", "products_clean.csv"),
    ("staging.sellers", "sellers_clean.csv"),
    ("staging.product_category_name_translation", "product_category_name_translation_clean.csv"),
]


def find_psql() -> str:
    """Locate psql.exe via env override, PATH, or standard Windows install path."""
    override = os.getenv("PSQL_PATH")
    if override and Path(override).exists():
        return override
    in_path = shutil.which("psql")
    if in_path:
        return in_path
    # Check common Windows PostgreSQL install locations (newest first)
    pg_root = Path(r"C:\Program Files\PostgreSQL")
    if pg_root.exists():
        candidates = sorted(pg_root.glob("*/bin/psql.exe"), reverse=True)
        if candidates:
            return str(candidates[0])
    raise FileNotFoundError(
        "psql executable not found. Add PostgreSQL bin folder to PATH or set PSQL_PATH in .env."
    )


def get_pg_env() -> dict:
    env = os.environ.copy()
    env["PGHOST"] = os.getenv("PGHOST", "localhost")
    env["PGPORT"] = str(os.getenv("PGPORT", "5432"))
    env["PGUSER"] = os.getenv("PGUSER", "postgres")
    env["PGDATABASE"] = os.getenv("PGDATABASE", "ecommerce_analytics")
    if os.getenv("PGPASSWORD"):
        env["PGPASSWORD"] = os.getenv("PGPASSWORD")
    env["PGCLIENTENCODING"] = "UTF8"
    return env


def run_psql_file(psql: str, env: dict, sql_file: Path, capture: bool = False) -> str:
    cmd = [psql, "-v", "ON_ERROR_STOP=1", "-f", str(sql_file)]
    res = subprocess.run(cmd, env=env, capture_output=capture, text=True, encoding="utf-8")
    if res.returncode != 0:
        err = res.stderr if capture else ""
        raise RuntimeError(f"SQL script failed ({sql_file.name}):\n{err}")
    return res.stdout if capture else ""


def run_psql_cmd(psql: str, env: dict, sql_cmd: str, capture: bool = True) -> str:
    cmd = [psql, "-v", "ON_ERROR_STOP=1", "-t", "-A", "-c", sql_cmd]
    res = subprocess.run(cmd, env=env, capture_output=capture, text=True, encoding="utf-8")
    if res.returncode != 0:
        raise RuntimeError(f"SQL command failed: {sql_cmd}\n{res.stderr}")
    return res.stdout.strip()


def ensure_database_exists(psql: str, env: dict) -> None:
    target_db = env["PGDATABASE"]
    admin_env = env.copy()
    admin_env["PGDATABASE"] = "postgres"
    exists = run_psql_cmd(
        psql,
        admin_env,
        f"SELECT 1 FROM pg_database WHERE datname = '{target_db}';",
    )
    if exists != "1":
        print(f"Creating database '{target_db}' ...")
        run_psql_cmd(psql, admin_env, f'CREATE DATABASE "{target_db}";', capture=True)
        print(f"  Created '{target_db}'.")
    else:
        print(f"Database '{target_db}' already exists.")


def load_staging_csvs(psql: str, env: dict) -> None:
    print("\nLoading 9 cleaned CSVs into staging schema via COPY ...")
    for table, csv_name in STAGING_LOAD_MAP:
        csv_path = (PROCESSED_DIR / csv_name).resolve()
        if not csv_path.exists():
            raise FileNotFoundError(f"Missing cleaned CSV: {csv_path}")
        # Forward slashes work reliably for psql \copy on Windows
        pg_path = str(csv_path).replace("\\", "/")
        copy_sql = (
            f"\\copy {table} FROM '{pg_path}' "
            f"WITH (FORMAT csv, HEADER true, DELIMITER ',', NULL '', ENCODING 'UTF8');"
        )
        run_psql_cmd(psql, env, copy_sql, capture=True)
        loaded_count = int(run_psql_cmd(psql, env, f"SELECT COUNT(*) FROM {table};"))
        # Count CSV data rows (header excluded)
        with open(csv_path, "r", encoding="utf-8") as f:
            expected_count = sum(1 for _ in f) - 1
        # Fallback for multi-line quoted text fields in reviews
        if table == "staging.order_reviews" and loaded_count != expected_count:
            import pandas as pd
            expected_count = len(pd.read_csv(csv_path, usecols=[0]))
        status = "OK" if loaded_count == expected_count else "MISMATCH"
        print(f"  [{status}] {table:<45} loaded={loaded_count:>8,} | csv={expected_count:>8,}")
        if loaded_count != expected_count:
            raise RuntimeError(f"Row count mismatch for {table}: loaded={loaded_count}, expected={expected_count}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Load Olist cleaned CSVs into PostgreSQL.")
    parser.add_argument("--run-analysis", action="store_true", help="Also execute 06_business_analysis.sql")
    parser.add_argument("--output-analysis", type=str, default=None, help="Optional file path to save analysis output")
    args = parser.parse_args()

    # Load .env if present (does not override already-set environment variables)
    env_file = ROOT_DIR / ".env"
    if env_file.exists():
        load_dotenv(env_file)

    if not os.getenv("PGPASSWORD"):
        print(
            "ERROR: PGPASSWORD is not set.\n"
            "Copy .env.example to .env and fill in your PostgreSQL password, "
            "or set PGPASSWORD in your environment before running this script.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    psql = find_psql()
    env = get_pg_env()
    print(f"Using psql: {psql}")
    print(f"Target: {env['PGUSER']}@{env['PGHOST']}:{env['PGPORT']}/{env['PGDATABASE']}")

    ensure_database_exists(psql, env)

    for sql_name in ["01_create_schemas.sql", "02_create_staging_tables.sql"]:
        print(f"\nRunning sql/{sql_name} ...")
        run_psql_file(psql, env, SQL_DIR / sql_name)

    load_staging_csvs(psql, env)

    for sql_name in ["03_create_dimensions.sql", "04_create_fact_tables.sql", "05_create_analytics_views.sql"]:
        print(f"\nRunning sql/{sql_name} ...")
        run_psql_file(psql, env, SQL_DIR / sql_name)

    print("\nRunning sql/07_validation_queries.sql ...")
    val_out = run_psql_file(psql, env, SQL_DIR / "07_validation_queries.sql", capture=True)
    print(val_out)

    if args.run_analysis:
        print("\nRunning sql/06_business_analysis.sql ...")
        ana_out = run_psql_file(psql, env, SQL_DIR / "06_business_analysis.sql", capture=True)
        if args.output_analysis:
            out_path = Path(args.output_analysis)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(ana_out, encoding="utf-8")
            print(f"Saved business analysis output to: {out_path}")
        else:
            print(ana_out)

    print("\nDone! PostgreSQL warehouse and analytical views are ready.")


if __name__ == "__main__":
    main()
