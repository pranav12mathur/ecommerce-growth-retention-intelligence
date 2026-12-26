"""
Phase 4 Master Pipeline Runner
------------------------------
Verifies PostgreSQL connectivity and required views, creates output folders,
and executes Analyses 1-5 in dependency order with clear logging.
Exits with a nonzero code if any check or analysis fails.

Usage (from project root):
    python analysis/run_all.py
"""

import importlib.util
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ANALYSIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))

from analysis.utils.db_connection import verify_database_ready
from analysis.utils.plotting import CHARTS_DIR, TABLES_DIR

PIPELINE_STEPS = [
    ("01_revenue_growth_analysis.py", "Analysis 1 — Revenue & Growth"),
    ("02_customer_retention_analysis.py", "Analysis 2 — Customer Retention & RFM"),
    ("03_delivery_satisfaction_analysis.py", "Analysis 3 — Delivery & Satisfaction"),
    ("04_seller_category_analysis.py", "Analysis 4 — Seller & Category Performance"),
    ("05_business_recommendations.py", "Analysis 5 — Business Recommendations"),
]


def load_and_run(script_name: str):
    path = ANALYSIS_DIR / script_name
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load script: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.run()


def main() -> None:
    t_start = time.time()
    print("=" * 75)
    print("PHASE 4: PYTHON EXPLORATORY, STATISTICAL & BUSINESS ANALYSIS PIPELINE")
    print("=" * 75)

    # Ensure output directories exist
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    # Verify PostgreSQL connection & all 9 analytics views
    ok, missing = verify_database_ready()
    if not ok:
        print(f"ERROR: Missing required PostgreSQL views: {missing}", file=sys.stderr)
        raise SystemExit(1)

    # Execute all 5 analyses in dependency order (fail loudly on any error)
    for script_name, label in PIPELINE_STEPS:
        step_start = time.time()
        print(f"\n>>> Starting: {label} ({script_name})")
        load_and_run(script_name)
        print(f"<<< Completed: {label} in {time.time() - step_start:.1f}s")

    # Output inventory validation
    charts = sorted(CHARTS_DIR.glob("*.png"))
    tables = sorted(TABLES_DIR.glob("*.csv"))
    print("\n" + "=" * 75)
    print(
        f"PIPELINE COMPLETE in {time.time() - t_start:.1f}s | "
        f"Charts generated: {len(charts)} | Tables generated: {len(tables)}"
    )
    print("=" * 75)
    if len(charts) == 0 or len(tables) == 0:
        print("ERROR: Expected output charts and tables were not generated.", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
