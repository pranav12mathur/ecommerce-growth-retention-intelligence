"""
Phase 2: Data Cleaning and Preparation
--------------------------------------
Reads all 9 raw CSV files from data/raw/ in READ-ONLY mode,
applies documented, reproducible cleaning rules,
saves cleaned CSV files to data/processed/,
and runs comprehensive validation checks.

Usage (from project root):
    python scripts/02_data_cleaning.py

Rules followed:
- Never modifies, overwrites, or deletes raw CSV files.
- Preserves valid business records even when optional text/metadata is missing.
- Flags lifecycle date anomalies instead of silently deleting rows.
- Does NOT fabricate missing data or synthetic records.
- Preserves 5-character Brazilian ZIP code prefixes with leading zeros.
"""

import hashlib
import re
import unicodedata
from pathlib import Path

import pandas as pd

# Project paths (relative to project root via script location)
ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

RAW_FILES = [
    "olist_customers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]

# Wider Brazil bounding box that INCLUDES valid island territory Fernando de Noronha (lat -3.85, lng -32.42)
BRAZIL_LAT_MIN = -34.0
BRAZIL_LAT_MAX = 6.0
BRAZIL_LNG_MIN = -75.0
BRAZIL_LNG_MAX = -32.0

# Core continuous, high-volume operating window identified in Phase 1 audit
CORE_START = pd.Timestamp("2017-01-01 00:00:00")
CORE_END = pd.Timestamp("2018-08-31 23:59:59")


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hash of a file to verify raw data is never altered."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_text(series: pd.Series) -> pd.Series:
    """Lowercase, strip Portuguese accents, trim, and collapse repeated spaces."""
    def _clean(val):
        if pd.isna(val):
            return val
        s = str(val).strip().lower()
        if s == "":
            return pd.NA
        # Remove diacritics/accents (e.g., "são paulo" -> "sao paulo")
        s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
        s = re.sub(r"\s+", " ", s).strip()
        return s

    return series.apply(_clean)


def standardize_zip(series: pd.Series) -> pd.Series:
    """Preserve ZIP code prefixes as 5-character zero-padded strings."""
    return series.astype(str).str.strip().str.zfill(5)


def mode_alpha_tiebreak(series: pd.Series) -> str:
    """Return the most frequent value; break ties alphabetically for reproducibility."""
    counts = series.value_counts()
    max_count = counts.max()
    winners = sorted(counts[counts == max_count].index.tolist())
    return winners[0]


def has_utf8_bom(path: Path) -> bool:
    with open(path, "rb") as f:
        return f.read(3) == b"\xef\xbb\xbf"


def print_missing_summary(name: str, before: pd.DataFrame, after: pd.DataFrame) -> None:
    print(f"\n  [{name}] Rows: {len(before):,} -> {len(after):,}")
    b_miss = before.isna().sum()
    b_miss = b_miss[b_miss > 0]
    a_miss = after.isna().sum()
    a_miss = a_miss[a_miss > 0]
    print(f"    Missing before: {dict(b_miss) if len(b_miss) else 'None'}")
    print(f"    Missing after : {dict(a_miss) if len(a_miss) else 'None'}")


def clean_customers() -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = pd.read_csv(RAW_DIR / "olist_customers_dataset.csv", dtype={"customer_zip_code_prefix": str})
    df = raw.copy()

    df["customer_id"] = df["customer_id"].astype(str).str.strip()
    df["customer_unique_id"] = df["customer_unique_id"].astype(str).str.strip()
    df["customer_zip_code_prefix"] = standardize_zip(df["customer_zip_code_prefix"])
    df["customer_city"] = normalize_text(df["customer_city"])
    df["customer_state"] = df["customer_state"].astype(str).str.strip().str.upper()

    return raw, df


def clean_geolocation() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    raw = pd.read_csv(RAW_DIR / "olist_geolocation_dataset.csv", dtype={"geolocation_zip_code_prefix": str})
    df = raw.copy()
    stats = {}

    # 1. Standardize ZIP prefix as 5-char string and clean text fields
    df["geolocation_zip_code_prefix"] = standardize_zip(df["geolocation_zip_code_prefix"])
    df["geolocation_city"] = normalize_text(df["geolocation_city"])
    df["geolocation_state"] = df["geolocation_state"].astype(str).str.strip().str.upper()

    # 2. Drop exact duplicate rows (on original raw columns BEFORE text normalization, to match audit exactly)
    raw_dup_count = int(raw.duplicated().sum())
    df_dedup = df.loc[~raw.duplicated()].copy()
    stats["raw_exact_duplicates_dropped"] = raw_dup_count
    stats["rows_after_exact_dedup"] = len(df_dedup)

    # Also track any additional duplicates created solely by accent/case normalization
    norm_dup_count = int(df_dedup.duplicated().sum())
    df_dedup = df_dedup.drop_duplicates().copy()
    stats["extra_norm_duplicates_dropped"] = norm_dup_count
    stats["rows_after_norm_dedup"] = len(df_dedup)

    # 3. Filter clearly invalid out-of-Brazil coordinates (retains Fernando de Noronha!)
    in_brazil = (
        df_dedup["geolocation_lat"].between(BRAZIL_LAT_MIN, BRAZIL_LAT_MAX)
        & df_dedup["geolocation_lng"].between(BRAZIL_LNG_MIN, BRAZIL_LNG_MAX)
    )
    stats["invalid_coord_rows_excluded"] = int((~in_brazil).sum())
    all_raw_zips = set(df["geolocation_zip_code_prefix"].unique())
    valid_zips = set(df_dedup.loc[in_brazil, "geolocation_zip_code_prefix"].unique())
    stats["zips_lost_due_to_coord_filter"] = sorted(all_raw_zips - valid_zips)
    stats["zips_lost_count"] = len(stats["zips_lost_due_to_coord_filter"])

    df_valid = df_dedup.loc[in_brazil].copy()
    stats["valid_unique_coord_rows_aggregated"] = len(df_valid)

    # 4. Aggregate to ONE row per 5-char ZIP code prefix
    #    - lat/lng: MEDIAN (robust against remaining local coordinate outliers)
    #    - city/state: MODE (most frequent normalized value; alphabetical tie-break)
    zip_stats = df_valid.groupby("geolocation_zip_code_prefix", as_index=False).agg(
        geolocation_lat=("geolocation_lat", "median"),
        geolocation_lng=("geolocation_lng", "median"),
        geolocation_city=("geolocation_city", mode_alpha_tiebreak),
        geolocation_state=("geolocation_state", mode_alpha_tiebreak),
        sample_point_count=("geolocation_lat", "size"),
        distinct_state_count=("geolocation_state", "nunique"),
        distinct_city_count=("geolocation_city", "nunique"),
    )
    zip_stats["geolocation_lat"] = zip_stats["geolocation_lat"].round(6)
    zip_stats["geolocation_lng"] = zip_stats["geolocation_lng"].round(6)
    zip_stats["had_multiple_states"] = zip_stats["distinct_state_count"] > 1
    zip_stats["had_multiple_city_names"] = zip_stats["distinct_city_count"] > 1

    # Drop helper count columns? Keeping them makes the centroid transparency interview-ready!
    stats["multi_state_zips_resolved"] = int(zip_stats["had_multiple_states"].sum())
    stats["multi_city_zips_resolved"] = int(zip_stats["had_multiple_city_names"].sum())
    stats["final_zip_count"] = len(zip_stats)

    return raw, zip_stats, stats


def clean_orders() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    raw = pd.read_csv(RAW_DIR / "olist_orders_dataset.csv")
    df = raw.copy()

    df["order_id"] = df["order_id"].astype(str).str.strip()
    df["customer_id"] = df["customer_id"].astype(str).str.strip()
    df["order_status"] = df["order_status"].astype(str).str.strip().str.lower()

    dt_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for col in dt_cols:
        raw_nulls = int(df[col].isna().sum())
        df[col] = pd.to_datetime(df[col], errors="coerce")
        if int(df[col].isna().sum()) != raw_nulls:
            raise ValueError(f"Unparseable datetime introduced in orders.{col}")

    # Flag lifecycle & missingness anomalies WITHOUT dropping or altering raw dates
    p = df["order_purchase_timestamp"]
    a = df["order_approved_at"]
    c = df["order_delivered_carrier_date"]
    d = df["order_delivered_customer_date"]
    is_deliv = df["order_status"] == "delivered"
    is_cancel = df["order_status"] == "canceled"

    df["is_delivered_missing_date"] = is_deliv & d.isna()
    df["is_delivered_missing_carrier_date"] = is_deliv & c.isna()
    df["is_delivered_missing_approved_at"] = is_deliv & a.isna()
    df["is_canceled_with_delivery_date"] = is_cancel & d.notna()
    df["is_carrier_before_purchase"] = c < p
    df["is_carrier_before_approved"] = c < a
    df["is_delivered_before_carrier"] = d < c

    anomaly_cols = [
        "is_delivered_missing_date",
        "is_delivered_missing_carrier_date",
        "is_delivered_missing_approved_at",
        "is_canceled_with_delivery_date",
        "is_carrier_before_purchase",
        "is_carrier_before_approved",
        "is_delivered_before_carrier",
    ]
    df["has_lifecycle_anomaly"] = df[anomaly_cols].any(axis=1)

    # Convenience flag for the 20 complete high-volume operating months (2017-01 to 2018-08)
    df["is_core_window"] = p.between(CORE_START, CORE_END)

    stats = {col: int(df[col].sum()) for col in anomaly_cols + ["has_lifecycle_anomaly", "is_core_window"]}
    return raw, df, stats


def clean_order_items() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    raw = pd.read_csv(RAW_DIR / "olist_order_items_dataset.csv")
    df = raw.copy()

    df["order_id"] = df["order_id"].astype(str).str.strip()
    df["order_item_id"] = df["order_item_id"].astype("int64")
    df["product_id"] = df["product_id"].astype(str).str.strip()
    df["seller_id"] = df["seller_id"].astype(str).str.strip()

    raw_nulls = int(df["shipping_limit_date"].isna().sum())
    df["shipping_limit_date"] = pd.to_datetime(df["shipping_limit_date"], errors="coerce")
    if int(df["shipping_limit_date"].isna().sum()) != raw_nulls:
        raise ValueError("Unparseable datetime introduced in order_items.shipping_limit_date")

    df["price"] = df["price"].astype("float64").round(2)
    df["freight_value"] = df["freight_value"].astype("float64").round(2)

    # Flag suspicious shipping limit dates (after 2018-12-31, i.e., 2020 outliers for 2017 orders)
    df["is_shipping_limit_outlier"] = df["shipping_limit_date"] > pd.Timestamp("2018-12-31 23:59:59")
    # Flag zero freight (possibly valid free-shipping promos — preserved, not altered)
    df["is_zero_freight"] = df["freight_value"] == 0.0

    stats = {
        "shipping_limit_outliers": int(df["is_shipping_limit_outlier"].sum()),
        "zero_freight_rows": int(df["is_zero_freight"].sum()),
    }
    return raw, df, stats


def clean_order_payments() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    raw = pd.read_csv(RAW_DIR / "olist_order_payments_dataset.csv")
    df = raw.copy()

    df["order_id"] = df["order_id"].astype(str).str.strip()
    df["payment_sequential"] = df["payment_sequential"].astype("int64")
    df["payment_type"] = df["payment_type"].astype(str).str.strip().str.lower()
    df["payment_installments"] = df["payment_installments"].astype("int64")
    df["payment_value"] = df["payment_value"].astype("float64").round(2)

    # Flag anomalies without dropping or fabricating values
    df["is_payment_type_undefined"] = df["payment_type"] == "not_defined"
    df["is_zero_payment_value"] = df["payment_value"] == 0.0
    df["is_invalid_installments"] = (df["payment_type"] == "credit_card") & (df["payment_installments"] == 0)

    stats = {
        "not_defined_rows": int(df["is_payment_type_undefined"].sum()),
        "zero_payment_rows": int(df["is_zero_payment_value"].sum()),
        "invalid_cc_installments_rows": int(df["is_invalid_installments"].sum()),
    }
    return raw, df, stats


def clean_order_reviews(orders_clean: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    raw = pd.read_csv(RAW_DIR / "olist_order_reviews_dataset.csv")
    df = raw.copy()

    df["review_id"] = df["review_id"].astype(str).str.strip()
    df["order_id"] = df["order_id"].astype(str).str.strip()
    df["review_score"] = df["review_score"].astype("int64")

    # Trim comment text; convert empty/whitespace-only strings to real NaN
    ws_replaced = {}
    for col in ["review_comment_title", "review_comment_message"]:
        raw_na = int(df[col].isna().sum())
        cleaned_col = df[col].apply(
            lambda x: pd.NA if pd.isna(x) or str(x).strip() == "" else str(x).strip()
        )
        ws_replaced[col] = int(cleaned_col.isna().sum()) - raw_na
        df[col] = cleaned_col

    for col in ["review_creation_date", "review_answer_timestamp"]:
        raw_nulls = int(df[col].isna().sum())
        df[col] = pd.to_datetime(df[col], errors="coerce")
        if int(df[col].isna().sum()) != raw_nulls:
            raise ValueError(f"Unparseable datetime introduced in order_reviews.{col}")

    # Optional text presence flags
    df["has_comment_title"] = df["review_comment_title"].notna()
    df["has_comment_message"] = df["review_comment_message"].notna()

    # Duplicate key flags (preserve all 99,224 rows; composite key is (review_id, order_id))
    df["is_shared_review_id"] = df.duplicated(subset=["review_id"], keep=False)
    df["is_multi_review_order"] = df.duplicated(subset=["order_id"], keep=False)

    # Cross-table lifecycle flags (lookup only — keeps exact row count of 99,224!)
    ord_dates = orders_clean[["order_id", "order_purchase_timestamp", "order_delivered_customer_date"]].copy()
    merged = df[["order_id", "review_creation_date"]].merge(ord_dates, on="order_id", how="left")
    df["is_review_before_purchase"] = (
        merged["review_creation_date"] < merged["order_purchase_timestamp"]
    ).values
    df["is_review_before_delivery"] = (
        merged["review_creation_date"] < merged["order_delivered_customer_date"]
    ).values

    stats = {
        "whitespace_title_to_null": ws_replaced["review_comment_title"],
        "whitespace_message_to_null": ws_replaced["review_comment_message"],
        "shared_review_id_rows": int(df["is_shared_review_id"].sum()),
        "multi_review_order_rows": int(df["is_multi_review_order"].sum()),
        "review_before_purchase": int(df["is_review_before_purchase"].sum()),
        "review_before_delivery": int(df["is_review_before_delivery"].sum()),
    }
    return raw, df, stats


def clean_products(translation_clean: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    raw = pd.read_csv(RAW_DIR / "olist_products_dataset.csv")
    df = raw.copy()

    # Fix misspelled raw column headers ("lenght" -> "length")
    df = df.rename(
        columns={
            "product_name_lenght": "product_name_length",
            "product_description_lenght": "product_description_length",
        }
    )

    df["product_id"] = df["product_id"].astype(str).str.strip()

    # Flag missing category before replacing null with 'unknown' (preserves all 610 products & GMV!)
    df["is_category_missing"] = df["product_category_name"].isna()
    df["product_category_name"] = normalize_text(df["product_category_name"]).fillna("unknown")

    # Convert count/dimension columns to pandas nullable integer (Int64)
    # Exports cleanly as integer strings (e.g., "40") with empty cells for missing values
    int_cols = [
        "product_name_length",
        "product_description_length",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ]
    for col in int_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").round().astype("Int64")

    # Flag anomalies without fabricating replacements
    valid_trans_cats = set(translation_clean["product_category_name"].unique())
    df["is_category_untranslated"] = (~df["is_category_missing"]) & (
        ~df["product_category_name"].isin(valid_trans_cats)
    )
    df["is_weight_zero"] = df["product_weight_g"].fillna(-1) == 0
    df["is_dimensions_missing"] = (
        df[["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]]
        .isna()
        .any(axis=1)
    )

    stats = {
        "missing_category_flagged_unknown": int(df["is_category_missing"].sum()),
        "untranslated_category_products": int(df["is_category_untranslated"].sum()),
        "zero_weight_products": int(df["is_weight_zero"].sum()),
        "missing_dimensions_products": int(df["is_dimensions_missing"].sum()),
    }
    return raw, df, stats


def clean_sellers() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    raw = pd.read_csv(RAW_DIR / "olist_sellers_dataset.csv", dtype={"seller_zip_code_prefix": str})
    df = raw.copy()

    df["seller_id"] = df["seller_id"].astype(str).str.strip()
    df["seller_zip_code_prefix"] = standardize_zip(df["seller_zip_code_prefix"])
    df["seller_state"] = df["seller_state"].astype(str).str.strip().str.upper()

    # Keep original text for full auditability
    df["seller_city_raw"] = df["seller_city"].astype(str)

    # Known Brazilian state names & abbreviations (lowercase, no accents) used as suffixes
    state_tokens = {
        "ac", "al", "am", "ap", "ba", "ce", "df", "es", "go", "ma", "mg", "ms", "mt",
        "pa", "pb", "pe", "pi", "pr", "rj", "rn", "ro", "rr", "rs", "sc", "se", "sp", "to",
        "acre", "alagoas", "amapa", "amazonas", "bahia", "ceara", "distrito federal",
        "espirito santo", "goias", "maranhao", "mato grosso", "mato grosso do sul",
        "minas gerais", "para", "paraiba", "parana", "pernambuco", "piaui",
        "rio de janeiro", "rio grande do norte", "rio grande do sul", "rondonia",
        "roraima", "santa catarina", "sao paulo", "sergipe", "tocantins",
    }

    def _clean_seller_city(val: str) -> tuple[str, bool]:
        s = unicodedata.normalize("NFKD", str(val).strip().lower()).encode("ascii", "ignore").decode("ascii")
        s = re.sub(r"\s+", " ", s).strip()

        # Email address or digits-only string is NOT a valid city -> mark 'unknown' (no guessing!)
        if "@" in s or re.fullmatch(r"\d+", s):
            return "unknown", True

        # Check for "<city> / <state>" or "<city> \ <state>" pattern
        if "/" in s or "\\" in s:
            parts = [p.strip() for p in re.split(r"[/\\]+", s) if p.strip()]
            if len(parts) == 2 and parts[1] in state_tokens:
                city_part = parts[0]
                # Keep city name clean, but flag shorthand like "sp" or "sbc" for transparency
                if city_part in {"sp", "sbc"}:
                    return city_part, True
                return city_part, True
            return s, True

        return s, False

    cleaned_results = df["seller_city"].apply(_clean_seller_city)
    df["seller_city"] = cleaned_results.apply(lambda x: x[0])
    df["is_seller_city_cleaned_or_suspect"] = cleaned_results.apply(lambda x: x[1])
    df["is_seller_city_unknown"] = df["seller_city"] == "unknown"

    stats = {
        "seller_city_flagged": int(df["is_seller_city_cleaned_or_suspect"].sum()),
        "seller_city_set_unknown": int(df["is_seller_city_unknown"].sum()),
        "unique_city_before": int(raw["seller_city"].nunique()),
        "unique_city_after": int(df["seller_city"].nunique()),
    }
    return raw, df, stats


def clean_translation() -> tuple[pd.DataFrame, pd.DataFrame]:
    # Read with utf-8-sig to strip the UTF-8 BOM detected in Phase 1
    raw = pd.read_csv(RAW_DIR / "product_category_name_translation.csv", encoding="utf-8-sig")
    df = raw.copy()

    df["product_category_name"] = normalize_text(df["product_category_name"])
    df["product_category_name_english"] = normalize_text(df["product_category_name_english"])

    return raw, df


def run_validations(
    initial_hashes: dict,
    cleaned_map: dict,
    raw_map: dict,
    output_paths: dict,
) -> list[tuple[str, bool, str]]:
    """Run all Phase 2 validation checks and return (check_name, passed, detail)."""
    checks = []

    def record(name: str, passed: bool, detail: str) -> None:
        checks.append((name, passed, detail))
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {name}: {detail}")

    print("\n" + "=" * 85)
    print("VALIDATION CHECKS")
    print("=" * 85)

    # 1. Raw files unchanged (SHA-256)
    changed = [f for f in RAW_FILES if sha256_file(RAW_DIR / f) != initial_hashes[f]]
    record(
        "Raw CSV integrity (SHA-256)",
        len(changed) == 0,
        "All 9 raw CSVs unchanged." if not changed else f"Changed: {changed}",
    )

    # 2. Reload cleaned CSVs & verify row counts + no UTF-8 BOM
    reloaded = {}
    zip_cols = {
        "customers_clean.csv": "customer_zip_code_prefix",
        "sellers_clean.csv": "seller_zip_code_prefix",
        "geolocation_clean.csv": "geolocation_zip_code_prefix",
    }
    reload_ok = True
    bom_files = []
    for fname, path in output_paths.items():
        if has_utf8_bom(path):
            bom_files.append(fname)
        dtype_arg = {zip_cols[fname]: str} if fname in zip_cols else None
        r = pd.read_csv(path, dtype=dtype_arg)
        reloaded[fname] = r
        if len(r) != len(cleaned_map[fname]):
            reload_ok = False
    record("Cleaned files reload cleanly", reload_ok, f"{len(reloaded)}/9 CSVs reloaded with matching row counts.")
    record("No UTF-8 BOM in cleaned CSVs", len(bom_files) == 0, "All 9 clean CSVs are BOM-free UTF-8." if not bom_files else f"BOM in: {bom_files}")

    # 3. Primary key uniqueness & non-null checks
    pk_specs = {
        "customers_clean.csv": ["customer_id"],
        "orders_clean.csv": ["order_id"],
        "order_items_clean.csv": ["order_id", "order_item_id"],
        "order_payments_clean.csv": ["order_id", "payment_sequential"],
        "order_reviews_clean.csv": ["review_id", "order_id"],
        "products_clean.csv": ["product_id"],
        "sellers_clean.csv": ["seller_id"],
        "product_category_name_translation_clean.csv": ["product_category_name"],
        "geolocation_clean.csv": ["geolocation_zip_code_prefix"],
    }
    for fname, pks in pk_specs.items():
        df = reloaded[fname]
        nulls = int(df[pks].isna().any(axis=1).sum())
        dups = int(df.duplicated(subset=pks).sum())
        record(f"PK unique & non-null ({fname})", nulls == 0 and dups == 0, f"key={pks}, nulls={nulls}, dups={dups}")

    # 4. ZIP code leading-zero preservation
    raw_cust_lz = int(pd.read_csv(RAW_DIR / "olist_customers_dataset.csv", dtype=str)["customer_zip_code_prefix"].str.startswith("0").sum())
    cln_cust_z = reloaded["customers_clean.csv"]["customer_zip_code_prefix"]
    record(
        "ZIP leading zeros (customers)",
        bool((cln_cust_z.str.len() == 5).all() and int(cln_cust_z.str.startswith("0").sum()) == raw_cust_lz),
        f"all 5-char={bool((cln_cust_z.str.len()==5).all())}, leading-zero rows={int(cln_cust_z.str.startswith('0').sum()):,} (raw={raw_cust_lz:,})",
    )

    raw_sell_lz = int(pd.read_csv(RAW_DIR / "olist_sellers_dataset.csv", dtype=str)["seller_zip_code_prefix"].str.startswith("0").sum())
    cln_sell_z = reloaded["sellers_clean.csv"]["seller_zip_code_prefix"]
    record(
        "ZIP leading zeros (sellers)",
        bool((cln_sell_z.str.len() == 5).all() and int(cln_sell_z.str.startswith("0").sum()) == raw_sell_lz),
        f"all 5-char={bool((cln_sell_z.str.len()==5).all())}, leading-zero rows={int(cln_sell_z.str.startswith('0').sum()):,} (raw={raw_sell_lz:,})",
    )

    raw_geo_unique_lz = int(pd.read_csv(RAW_DIR / "olist_geolocation_dataset.csv", dtype=str)["geolocation_zip_code_prefix"].drop_duplicates().str.startswith("0").sum())
    cln_geo_z = reloaded["geolocation_clean.csv"]["geolocation_zip_code_prefix"]
    record(
        "ZIP leading zeros (geolocation)",
        bool((cln_geo_z.str.len() == 5).all() and int(cln_geo_z.str.startswith("0").sum()) == raw_geo_unique_lz),
        f"all 5-char={bool((cln_geo_z.str.len()==5).all())}, leading-zero unique zips={int(cln_geo_z.str.startswith('0').sum()):,} (raw={raw_geo_unique_lz:,})",
    )

    # 5. Financial consistency (exact to R$ 0.01)
    raw_price = round(float(raw_map["olist_order_items_dataset.csv"]["price"].sum()), 2)
    cln_price = round(float(reloaded["order_items_clean.csv"]["price"].sum()), 2)
    raw_freight = round(float(raw_map["olist_order_items_dataset.csv"]["freight_value"].sum()), 2)
    cln_freight = round(float(reloaded["order_items_clean.csv"]["freight_value"].sum()), 2)
    raw_pay = round(float(raw_map["olist_order_payments_dataset.csv"]["payment_value"].sum()), 2)
    cln_pay = round(float(reloaded["order_payments_clean.csv"]["payment_value"].sum()), 2)

    record("Financial sum (item price)", raw_price == cln_price, f"raw=R$ {raw_price:,.2f} | clean=R$ {cln_price:,.2f}")
    record("Financial sum (freight)", raw_freight == cln_freight, f"raw=R$ {raw_freight:,.2f} | clean=R$ {cln_freight:,.2f}")
    record("Financial sum (payment_value)", raw_pay == cln_pay, f"raw=R$ {raw_pay:,.2f} | clean=R$ {cln_pay:,.2f}")

    # 6. No accidental row loss on core tables (every table except geolocation has 100% row parity)
    core_pairs = [
        ("customers_clean.csv", "olist_customers_dataset.csv"),
        ("orders_clean.csv", "olist_orders_dataset.csv"),
        ("order_items_clean.csv", "olist_order_items_dataset.csv"),
        ("order_payments_clean.csv", "olist_order_payments_dataset.csv"),
        ("order_reviews_clean.csv", "olist_order_reviews_dataset.csv"),
        ("products_clean.csv", "olist_products_dataset.csv"),
        ("sellers_clean.csv", "olist_sellers_dataset.csv"),
        ("product_category_name_translation_clean.csv", "product_category_name_translation.csv"),
    ]
    lost = [c for c, r in core_pairs if len(reloaded[c]) != len(raw_map[r])]
    record("No row loss on 8 core tables", len(lost) == 0, "Exact 1:1 row preservation across all 8 core tables." if not lost else f"Mismatch: {lost}")

    # 7. Referential integrity + no geolocation join explosion
    o = reloaded["orders_clean.csv"]
    c = reloaded["customers_clean.csv"]
    oi = reloaded["order_items_clean.csv"]
    op = reloaded["order_payments_clean.csv"]
    orv = reloaded["order_reviews_clean.csv"]
    pr = reloaded["products_clean.csv"]
    se = reloaded["sellers_clean.csv"]
    ge = reloaded["geolocation_clean.csv"]

    fk_checks = [
        ("orders.customer_id -> customers", set(o["customer_id"]) - set(c["customer_id"])),
        ("order_items.order_id -> orders", set(oi["order_id"]) - set(o["order_id"])),
        ("order_items.product_id -> products", set(oi["product_id"]) - set(pr["product_id"])),
        ("order_items.seller_id -> sellers", set(oi["seller_id"]) - set(se["seller_id"])),
        ("order_payments.order_id -> orders", set(op["order_id"]) - set(o["order_id"])),
        ("order_reviews.order_id -> orders", set(orv["order_id"]) - set(o["order_id"])),
    ]
    for label, orphans in fk_checks:
        record(f"FK valid ({label})", len(orphans) == 0, f"orphans={len(orphans)}")

    cust_geo_join = c.merge(ge, left_on="customer_zip_code_prefix", right_on="geolocation_zip_code_prefix", how="left")
    sell_geo_join = se.merge(ge, left_on="seller_zip_code_prefix", right_on="geolocation_zip_code_prefix", how="left")
    record(
        "Geolocation join safe (customers)",
        len(cust_geo_join) == len(c),
        f"left join rows={len(cust_geo_join):,} (expected {len(c):,}); unmatched={int(cust_geo_join['geolocation_lat'].isna().sum()):,}",
    )
    record(
        "Geolocation join safe (sellers)",
        len(sell_geo_join) == len(se),
        f"left join rows={len(sell_geo_join):,} (expected {len(se):,}); unmatched={int(sell_geo_join['geolocation_lat'].isna().sum()):,}",
    )

    # 8. Geolocation coordinates strictly inside valid Brazil box
    geo_valid_box = bool(
        ge["geolocation_lat"].between(BRAZIL_LAT_MIN, BRAZIL_LAT_MAX).all()
        and ge["geolocation_lng"].between(BRAZIL_LNG_MIN, BRAZIL_LNG_MAX).all()
    )
    record(
        "Geolocation coords inside Brazil box",
        geo_valid_box,
        f"lat=[{ge['geolocation_lat'].min():.4f}, {ge['geolocation_lat'].max():.4f}], lng=[{ge['geolocation_lng'].min():.4f}, {ge['geolocation_lng'].max():.4f}]",
    )

    return checks


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 85)
    print("PHASE 2: DATA CLEANING AND PREPARATION")
    print("=" * 85)

    # Capture SHA-256 hashes of all raw files BEFORE reading
    initial_hashes = {fname: sha256_file(RAW_DIR / fname) for fname in RAW_FILES}

    # Clean all 9 datasets
    raw_trans, cln_trans = clean_translation()
    raw_cust, cln_cust = clean_customers()
    raw_geo, cln_geo, geo_stats = clean_geolocation()
    raw_ord, cln_ord, ord_stats = clean_orders()
    raw_items, cln_items, items_stats = clean_order_items()
    raw_pay, cln_pay, pay_stats = clean_order_payments()
    raw_rev, cln_rev, rev_stats = clean_order_reviews(cln_ord)
    raw_prod, cln_prod, prod_stats = clean_products(cln_trans)
    raw_sell, cln_sell, sell_stats = clean_sellers()

    # Print detailed cleaning stats
    print_missing_summary("customers", raw_cust, cln_cust)
    print_missing_summary("geolocation", raw_geo, cln_geo)
    print(f"    Geolocation details: {geo_stats}")
    print_missing_summary("orders", raw_ord, cln_ord)
    print(f"    Orders flags: {ord_stats}")
    print_missing_summary("order_items", raw_items, cln_items)
    print(f"    Order items flags: {items_stats}")
    print_missing_summary("order_payments", raw_pay, cln_pay)
    print(f"    Payments flags: {pay_stats}")
    print_missing_summary("order_reviews", raw_rev, cln_rev)
    print(f"    Reviews flags: {rev_stats}")
    print_missing_summary("products", raw_prod, cln_prod)
    print(f"    Products flags: {prod_stats}")
    print_missing_summary("sellers", raw_sell, cln_sell)
    print(f"    Sellers details: {sell_stats}")
    print_missing_summary("translation", raw_trans, cln_trans)

    # Save cleaned CSV files (UTF-8 without BOM)
    cleaned_map = {
        "customers_clean.csv": cln_cust,
        "geolocation_clean.csv": cln_geo,
        "orders_clean.csv": cln_ord,
        "order_items_clean.csv": cln_items,
        "order_payments_clean.csv": cln_pay,
        "order_reviews_clean.csv": cln_rev,
        "products_clean.csv": cln_prod,
        "sellers_clean.csv": cln_sell,
        "product_category_name_translation_clean.csv": cln_trans,
    }
    raw_map = {
        "olist_customers_dataset.csv": raw_cust,
        "olist_geolocation_dataset.csv": raw_geo,
        "olist_orders_dataset.csv": raw_ord,
        "olist_order_items_dataset.csv": raw_items,
        "olist_order_payments_dataset.csv": raw_pay,
        "olist_order_reviews_dataset.csv": raw_rev,
        "olist_products_dataset.csv": raw_prod,
        "olist_sellers_dataset.csv": raw_sell,
        "product_category_name_translation.csv": raw_trans,
    }

    output_paths = {}
    print("\nSaving cleaned CSVs to data/processed/ ...")
    for fname, df in cleaned_map.items():
        out_path = PROCESSED_DIR / fname
        df.to_csv(out_path, index=False, encoding="utf-8")
        output_paths[fname] = out_path
        print(f"  Saved: data/processed/{fname} ({len(df):,} rows, {df.shape[1]} cols)")

    # Run all validation checks
    checks = run_validations(initial_hashes, cleaned_map, raw_map, output_paths)
    failed = [c for c in checks if not c[1]]
    passed = [c for c in checks if c[1]]

    print("\n" + "=" * 85)
    print(f"SUMMARY: {len(passed)}/{len(checks)} validation checks PASSED | {len(failed)} FAILED")
    print("=" * 85)

    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
