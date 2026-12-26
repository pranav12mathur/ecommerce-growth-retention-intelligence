"""
Reusable PostgreSQL connection utility using SQLAlchemy + psycopg + python-dotenv.
Never hardcodes or prints credentials.
"""

from contextlib import contextmanager
import os
from pathlib import Path
from typing import Iterator

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine, URL

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
ENV_PATH = ROOT_DIR / ".env"

REQUIRED_VIEWS = [
    "vw_order_summary",
    "vw_monthly_performance",
    "vw_customer_metrics",
    "vw_customer_retention",
    "vw_delivery_performance",
    "vw_category_performance",
    "vw_seller_performance",
    "vw_geographic_performance",
    "vw_review_performance",
]


def get_engine() -> Engine:
    """Create a SQLAlchemy Engine from local .env or environment variables."""
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH)

    password = os.getenv("PGPASSWORD")
    if not password:
        raise RuntimeError(
            "PGPASSWORD is not set. Configure your local .env file (never commit it) "
            "or set PGPASSWORD in your environment."
        )

    url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("PGUSER", "postgres"),
        password=password,
        host=os.getenv("PGHOST", "localhost"),
        port=int(os.getenv("PGPORT", "5432")),
        database=os.getenv("PGDATABASE", "ecommerce_analytics"),
    )
    return create_engine(url, pool_pre_ping=True)


@contextmanager
def db_connection() -> Iterator[Connection]:
    """Context-managed SQLAlchemy connection that disposes cleanly on exit."""
    engine = get_engine()
    try:
        with engine.connect() as conn:
            yield conn
    finally:
        engine.dispose()


def query_df(sql: str, params: dict | None = None) -> pd.DataFrame:
    """Execute a read-only SQL query and return a pandas DataFrame."""
    with db_connection() as conn:
        return pd.read_sql_query(text(sql), conn, params=params)


def verify_database_ready() -> tuple[bool, list[str]]:
    """Verify PostgreSQL connectivity and existence of all 9 required analytics views."""
    with db_connection() as conn:
        ver = conn.execute(text("SELECT version();")).scalar()
        rows = conn.execute(
            text(
                "SELECT table_name FROM information_schema.views "
                "WHERE table_schema = 'analytics';"
            )
        ).fetchall()
    present = {r[0] for r in rows}
    missing = [v for v in REQUIRED_VIEWS if v not in present]
    if missing:
        return False, missing
    print(f"Database ready: {ver.split(',')[0]}")
    return True, []
