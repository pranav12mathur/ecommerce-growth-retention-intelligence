"""
Phase 1: Data Understanding and Quality Audit
---------------------------------------------
Reads all 9 raw CSV files inside data/raw/ in READ-ONLY mode.
Does NOT modify, overwrite, clean, or delete any raw data.
Prints a comprehensive audit summary to the terminal (and optionally to a file).

Usage:
    python scripts/01_data_audit.py
"""

from pathlib import Path
import pandas as pd

# Keep console output readable and untruncated
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 220)
pd.set_option("display.max_colwidth", 60)

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

FILES = [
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

# Candidate keys to test for each table
CANDIDATE_KEYS = {
    "olist_customers_dataset.csv": [["customer_id"], ["customer_unique_id"]],
    "olist_geolocation_dataset.csv": [
        ["geolocation_zip_code_prefix"],
        ["geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng"],
    ],
    "olist_orders_dataset.csv": [["order_id"], ["customer_id"]],
    "olist_order_items_dataset.csv": [["order_id"], ["order_id", "order_item_id"]],
    "olist_order_payments_dataset.csv": [["order_id"], ["order_id", "payment_sequential"]],
    "olist_order_reviews_dataset.csv": [["review_id"], ["order_id"], ["review_id", "order_id"]],
    "olist_products_dataset.csv": [["product_id"]],
    "olist_sellers_dataset.csv": [["seller_id"]],
    "product_category_name_translation.csv": [
        ["product_category_name"],
        ["product_category_name_english"],
    ],
}

# Known timestamp / date columns per file
DATE_COLS = {
    "olist_orders_dataset.csv": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "olist_order_items_dataset.csv": ["shipping_limit_date"],
    "olist_order_reviews_dataset.csv": ["review_creation_date", "review_answer_timestamp"],
}


def section(title: str) -> None:
    print("\n" + "=" * 90)
    print(title)
    print("=" * 90)


def check_bom(path: Path) -> bool:
    with open(path, "rb") as f:
        return f.read(3) == b"\xef\xbb\xbf"


def load_all_tables() -> dict:
    tables = {}
    for fname in FILES:
        fpath = RAW_DIR / fname
        # Standard pandas read (to see default inferred dtypes)
        tables[fname] = pd.read_csv(fpath)
    return tables


def audit_basic_profiles(tables: dict) -> None:
    section("1. BASIC DATASET PROFILES")
    for fname in FILES:
        fpath = RAW_DIR / fname
        df = tables[fname]
        size_mb = fpath.stat().st_size / (1024 * 1024)
        has_bom = check_bom(fpath)

        print(f"\n--- FILE: {fname} ---")
        print(f"File size: {fpath.stat().st_size:,} bytes ({size_mb:.2f} MB) | UTF-8 BOM: {has_bom}")
        print(f"Rows: {len(df):,} | Columns: {df.shape[1]}")

        print("\nColumns and pandas-inferred data types:")
        for col in df.columns:
            print(f"  - {col!r}: {df[col].dtype} (unique non-null: {df[col].nunique(dropna=True):,})")

        print("\nFirst 5 rows:")
        print(df.head(5).to_string(index=True))

        # Missing values
        print("\nMissing values (NaN/null):")
        any_missing = False
        for col in df.columns:
            n_miss = int(df[col].isna().sum())
            pct_miss = (n_miss / len(df)) * 100
            if n_miss > 0:
                any_missing = True
            print(f"  - {col}: {n_miss:,} ({pct_miss:.2f}%)")
        if not any_missing:
            print("  (No missing values in any column.)")

        # Empty or whitespace-only strings
        obj_cols = df.select_dtypes(include=["object"]).columns
        ws_hits = {}
        for col in obj_cols:
            s = df[col].dropna().astype(str)
            n_ws = int((s.str.strip() == "").sum())
            if n_ws > 0:
                ws_hits[col] = n_ws
        if ws_hits:
            print(f"Whitespace-only/empty non-null strings: {ws_hits}")

        # Exact duplicate rows
        dup_rows = int(df.duplicated().sum())
        dup_pct = (dup_rows / len(df)) * 100
        print(f"\nExact duplicate rows (excluding first occurrence): {dup_rows:,} ({dup_pct:.2f}%)")

        # Candidate keys check
        print("\nCandidate primary key checks:")
        for keys in CANDIDATE_KEYS[fname]:
            null_in_key = int(df[keys].isna().any(axis=1).sum())
            dup_key_rows = int(df.duplicated(subset=keys, keep=False).sum())
            dup_key_excess = int(df.duplicated(subset=keys, keep="first").sum())
            n_unique_combos = len(df[keys].drop_duplicates())
            print(
                f"  - Key {keys}: unique combos={n_unique_combos:,} | "
                f"null rows={null_in_key:,} | extra duplicate rows={dup_key_excess:,} | "
                f"total rows sharing a key={dup_key_rows:,}"
            )


def audit_dates(tables: dict) -> None:
    section("2. DATE RANGES AND CHRONOLOGICAL CHECKS")
    for fname, cols in DATE_COLS.items():
        df = tables[fname]
        print(f"\n--- {fname} ---")
        parsed = {}
        for col in cols:
            dt = pd.to_datetime(df[col], errors="coerce")
            parsed[col] = dt
            n_null_raw = int(df[col].isna().sum())
            n_unparseable = int(dt.isna().sum()) - n_null_raw
            print(
                f"  - {col}: min={dt.min()} | max={dt.max()} | "
                f"null={n_null_raw:,} | unparseable={n_unparseable:,}"
            )

        if fname == "olist_orders_dataset.csv":
            p = parsed["order_purchase_timestamp"]
            a = parsed["order_approved_at"]
            c = parsed["order_delivered_carrier_date"]
            d = parsed["order_delivered_customer_date"]
            e = parsed["order_estimated_delivery_date"]

            print("\n  Order timestamp sequence checks (counts of suspicious pairs):")
            checks = [
                ("approved < purchase", (a < p)),
                ("delivered_carrier < purchase", (c < p)),
                ("delivered_carrier < approved", (c < a)),
                ("delivered_customer < purchase", (d < p)),
                ("delivered_customer < delivered_carrier", (d < c)),
                ("estimated_delivery < purchase", (e < p)),
                ("delivered_customer > estimated_delivery (late)", (d > e)),
                ("delivered_customer <= estimated_delivery (on-time/early)", (d <= e)),
            ]
            for label, mask in checks:
                print(f"    * {label}: {int(mask.sum()):,}")

            # Show monthly order volume to check completeness at edges
            print("\n  Orders by purchase year-month:")
            ym = p.dt.to_period("M").value_counts().sort_index()
            for period, count in ym.items():
                print(f"    {period}: {count:,}")

            # Missing timestamps by order_status
            print("\n  Missing timestamps by order_status:")
            tmp = df[["order_status"]].copy()
            for col in cols:
                tmp[f"{col}_null"] = df[col].isna().astype(int)
            grp = tmp.groupby("order_status").agg(
                order_count=("order_status", "size"),
                approved_null=("order_approved_at_null", "sum"),
                carrier_null=("order_delivered_carrier_date_null", "sum"),
                delivered_null=("order_delivered_customer_date_null", "sum"),
                estimated_null=("order_estimated_delivery_date_null", "sum"),
            )
            print(grp.to_string())

        if fname == "olist_order_reviews_dataset.csv":
            rc = parsed["review_creation_date"]
            ra = parsed["review_answer_timestamp"]
            print(f"\n  Review sequence check: answer < creation: {int((ra < rc).sum()):,}")
            # Join to orders to check review vs purchase / delivery
            ord_df = tables["olist_orders_dataset.csv"][
                ["order_id", "order_purchase_timestamp", "order_delivered_customer_date", "order_status"]
            ].copy()
            ord_df["purchase_dt"] = pd.to_datetime(ord_df["order_purchase_timestamp"], errors="coerce")
            ord_df["delivered_dt"] = pd.to_datetime(ord_df["order_delivered_customer_date"], errors="coerce")
            m = df[["order_id", "review_id", "review_score"]].copy()
            m["rc"] = rc
            m = m.merge(ord_df, on="order_id", how="left")
            print(f"  Review creation < order purchase: {int((m['rc'] < m['purchase_dt']).sum()):,}")
            print(f"  Review creation < order delivered_customer: {int((m['rc'] < m['delivered_dt']).sum()):,}")
            print(f"  Reviews for non-delivered orders: {int((m['order_status'] != 'delivered').sum()):,}")


def audit_suspicious_values(tables: dict) -> None:
    section("3. INVALID, SUSPICIOUS, AND DOMAIN-SPECIFIC VALUES")

    # --- CUSTOMERS ---
    print("\n--- olist_customers_dataset.csv ---")
    cust = tables["olist_customers_dataset.csv"]
    cust_str = pd.read_csv(RAW_DIR / "olist_customers_dataset.csv", dtype=str)
    print(f"Distinct customer_id: {cust['customer_id'].nunique():,}")
    print(f"Distinct customer_unique_id: {cust['customer_unique_id'].nunique():,}")
    print(f"Distinct customer_state ({cust['customer_state'].nunique()}): {sorted(cust['customer_state'].unique())}")
    print(f"Distinct customer_city: {cust['customer_city'].nunique():,}")
    print("customer_zip_code_prefix raw string length counts:")
    print(cust_str["customer_zip_code_prefix"].str.len().value_counts().sort_index().to_string())
    print(f"Leading-zero zip prefixes (lost when read as int): {int(cust_str['customer_zip_code_prefix'].str.startswith('0').sum()):,}")
    print(f"Uppercase/mixed-case cities: {int((cust['customer_city'] != cust['customer_city'].str.lower()).sum()):,}")
    print(f"Cities with accents/non-ASCII: {int(cust['customer_city'].str.contains(r'[^a-zA-Z0-9\s\-\'/]', regex=True, na=False).sum()):,}")

    # --- GEOLOCATION ---
    print("\n--- olist_geolocation_dataset.csv ---")
    geo = tables["olist_geolocation_dataset.csv"]
    geo_str = pd.read_csv(RAW_DIR / "olist_geolocation_dataset.csv", dtype=str)
    print(f"Total rows: {len(geo):,}")
    print(f"Exact duplicate rows: {int(geo.duplicated().sum()):,} ({geo.duplicated().mean()*100:.2f}%)")
    print(f"Distinct geolocation_zip_code_prefix: {geo['geolocation_zip_code_prefix'].nunique():,}")
    print(f"Distinct geolocation_state ({geo['geolocation_state'].nunique()}): {sorted(geo['geolocation_state'].unique())}")
    print(f"Distinct geolocation_city: {geo['geolocation_city'].nunique():,}")
    print("geolocation_zip_code_prefix raw string length counts:")
    print(geo_str["geolocation_zip_code_prefix"].str.len().value_counts().sort_index().to_string())
    print(f"Leading-zero zip prefixes: {int(geo_str['geolocation_zip_code_prefix'].str.startswith('0').sum()):,}")
    print(f"Lat min={geo['geolocation_lat'].min():.6f}, max={geo['geolocation_lat'].max():.6f}")
    print(f"Lng min={geo['geolocation_lng'].min():.6f}, max={geo['geolocation_lng'].max():.6f}")
    # Approximate Brazil bounding box: lat [-33.8, 5.3], lng [-74.0, -34.7]
    # Also Fernando de Noronha (~ -3.85, -32.42) is slightly east of -34.7
    outside_br_strict = (
        (geo["geolocation_lat"] < -33.8)
        | (geo["geolocation_lat"] > 5.3)
        | (geo["geolocation_lng"] < -74.0)
        | (geo["geolocation_lng"] > -34.7)
    )
    outside_br_wider = (
        (geo["geolocation_lat"] < -34.0)
        | (geo["geolocation_lat"] > 6.0)
        | (geo["geolocation_lng"] < -75.0)
        | (geo["geolocation_lng"] > -32.0)
    )
    print(f"Coords outside mainland Brazil box (lat -33.8..5.3, lng -74.0..-34.7): {int(outside_br_strict.sum()):,}")
    print(f"Coords clearly outside Brazil incl. islands (lat -34..6, lng -75..-32): {int(outside_br_wider.sum()):,}")
    if outside_br_wider.sum() > 0:
        print("Sample coords clearly outside Brazil:")
        print(geo[outside_br_wider].head(10).to_string(index=False))
    print(f"Cities with accents/non-ASCII: {int(geo['geolocation_city'].str.contains(r'[^a-zA-Z0-9\s\-\'/]', regex=True, na=False).sum()):,}")
    # Example city name variations for same zip prefix
    zip_city_counts = geo.groupby("geolocation_zip_code_prefix")["geolocation_city"].nunique()
    print(f"Zip prefixes with >1 distinct city spelling: {int((zip_city_counts > 1).sum()):,}")
    zip_state_counts = geo.groupby("geolocation_zip_code_prefix")["geolocation_state"].nunique()
    print(f"Zip prefixes with >1 distinct state: {int((zip_state_counts > 1).sum()):,}")
    if (zip_state_counts > 1).sum() > 0:
        sample_zips = zip_state_counts[zip_state_counts > 1].index[:5]
        print("Sample zip prefixes with >1 state:")
        print(geo[geo["geolocation_zip_code_prefix"].isin(sample_zips)].groupby(["geolocation_zip_code_prefix", "geolocation_state"]).size().to_string())

    # --- ORDERS ---
    print("\n--- olist_orders_dataset.csv ---")
    orders = tables["olist_orders_dataset.csv"]
    print("order_status distribution:")
    vc = orders["order_status"].value_counts(dropna=False)
    for k, v in vc.items():
        print(f"  {k}: {v:,} ({v/len(orders)*100:.2f}%)")

    # --- ORDER ITEMS ---
    print("\n--- olist_order_items_dataset.csv ---")
    items = tables["olist_order_items_dataset.csv"]
    for col in ["order_item_id", "price", "freight_value"]:
        s = items[col]
        print(
            f"  {col}: min={s.min()} | p50={s.median()} | mean={s.mean():.2f} | "
            f"p99={s.quantile(0.99):.2f} | max={s.max()} | "
            f"zero={int((s==0).sum()):,} | negative={int((s<0).sum()):,}"
        )
    print(f"  Total price sum (GMV excl. freight): R$ {items['price'].sum():,.2f}")
    print(f"  Total freight sum: R$ {items['freight_value'].sum():,.2f}")
    print(f"  Total price + freight: R$ {(items['price'] + items['freight_value']).sum():,.2f}")
    print(f"  Max items in a single order: {items.groupby('order_id').size().max()}")
    print(f"  Orders with >1 item row: {int((items.groupby('order_id').size() > 1).sum()):,}")
    print(f"  Orders with >1 distinct seller_id: {int((items.groupby('order_id')['seller_id'].nunique() > 1).sum()):,}")
    print(f"  Orders with >1 distinct product_id: {int((items.groupby('order_id')['product_id'].nunique() > 1).sum()):,}")
    # Check shipping_limit_date vs order_purchase_timestamp
    it_ord = items[["order_id", "shipping_limit_date"]].merge(
        orders[["order_id", "order_purchase_timestamp", "order_delivered_carrier_date"]],
        on="order_id",
        how="left",
    )
    sl = pd.to_datetime(it_ord["shipping_limit_date"], errors="coerce")
    op = pd.to_datetime(it_ord["order_purchase_timestamp"], errors="coerce")
    dc = pd.to_datetime(it_ord["order_delivered_carrier_date"], errors="coerce")
    print(f"  shipping_limit_date < order_purchase_timestamp: {int((sl < op).sum()):,}")
    print(f"  delivered_carrier_date > shipping_limit_date (seller late dispatch): {int((dc > sl).sum()):,}")

    # --- ORDER PAYMENTS ---
    print("\n--- olist_order_payments_dataset.csv ---")
    pay = tables["olist_order_payments_dataset.csv"]
    print("payment_type distribution:")
    for k, v in pay["payment_type"].value_counts(dropna=False).items():
        print(f"  {k}: {v:,} ({v/len(pay)*100:.2f}%)")
    for col in ["payment_sequential", "payment_installments", "payment_value"]:
        s = pay[col]
        print(
            f"  {col}: min={s.min()} | p50={s.median()} | mean={s.mean():.2f} | "
            f"max={s.max()} | zero={int((s==0).sum()):,} | negative={int((s<0).sum()):,}"
        )
    print(f"  Total payment_value sum: R$ {pay['payment_value'].sum():,.2f}")
    print(f"  Zero-value payments by payment_type:")
    print(pay[pay["payment_value"] == 0]["payment_type"].value_counts().to_string())
    print(f"  payment_installments == 0 rows: {int((pay['payment_installments']==0).sum()):,}")
    if (pay["payment_installments"] == 0).sum() > 0:
        print(pay[pay["payment_installments"] == 0]["payment_type"].value_counts().to_string())
    print(f"  not_defined payment_type rows:")
    print(pay[pay["payment_type"] == "not_defined"].to_string(index=False))

    # --- ORDER REVIEWS ---
    print("\n--- olist_order_reviews_dataset.csv ---")
    rev = tables["olist_order_reviews_dataset.csv"]
    print("review_score distribution:")
    for k, v in rev["review_score"].value_counts(dropna=False).sort_index().items():
        print(f"  {k}: {v:,} ({v/len(rev)*100:.2f}%)")
    dup_rev_ids = rev[rev.duplicated(subset=["review_id"], keep=False)]
    print(f"Rows sharing a duplicate review_id: {len(dup_rev_ids):,} (distinct duplicated review_ids: {dup_rev_ids['review_id'].nunique():,})")
    dup_rev_ord = rev[rev.duplicated(subset=["order_id"], keep=False)]
    print(f"Rows sharing a duplicate order_id in reviews: {len(dup_rev_ord):,} (distinct orders with >1 review: {dup_rev_ord['order_id'].nunique():,})")
    print(f"Exact duplicate (review_id, order_id) pairs: {int(rev.duplicated(subset=['review_id','order_id']).sum()):,}")

    # --- PRODUCTS ---
    print("\n--- olist_products_dataset.csv ---")
    prod = tables["olist_products_dataset.csv"]
    num_cols = [
        "product_name_lenght",
        "product_description_lenght",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ]
    for col in num_cols:
        s = prod[col]
        print(
            f"  {col}: min={s.min()} | p50={s.median()} | mean={s.mean():.2f} | "
            f"max={s.max()} | null={int(s.isna().sum()):,} | "
            f"zero={int((s==0).sum()):,} | negative={int((s<0).sum()):,}"
        )
    print(f"Distinct product_category_name (non-null): {prod['product_category_name'].nunique(dropna=True)}")

    # --- SELLERS ---
    print("\n--- olist_sellers_dataset.csv ---")
    sell = tables["olist_sellers_dataset.csv"]
    sell_str = pd.read_csv(RAW_DIR / "olist_sellers_dataset.csv", dtype=str)
    print(f"Distinct seller_id: {sell['seller_id'].nunique():,}")
    print(f"Distinct seller_state ({sell['seller_state'].nunique()}): {sorted(sell['seller_state'].unique())}")
    print(f"Distinct seller_city: {sell['seller_city'].nunique():,}")
    print("seller_zip_code_prefix raw string length counts:")
    print(sell_str["seller_zip_code_prefix"].str.len().value_counts().sort_index().to_string())
    print(f"Leading-zero zip prefixes: {int(sell_str['seller_zip_code_prefix'].str.startswith('0').sum()):,}")
    print(f"Cities with accents/non-ASCII: {int(sell['seller_city'].str.contains(r'[^a-zA-Z0-9\s\-\'/]', regex=True, na=False).sum()):,}")
    print("Top 5 suspicious/unusual seller_city strings (non-alpha or containing numbers/punctuation):")
    weird_sc = sell[sell["seller_city"].str.contains(r"[/0-9@\\]", regex=True, na=False)]["seller_city"].unique()
    print(f"  Count: {len(weird_sc)} | Examples: {list(weird_sc[:15])}")

    # --- TRANSLATION ---
    print("\n--- product_category_name_translation.csv ---")
    trans = tables["product_category_name_translation.csv"]
    print(f"Rows: {len(trans):,}")
    prod_cats = set(prod["product_category_name"].dropna().unique())
    trans_cats = set(trans["product_category_name"].dropna().unique())
    missing_in_trans = sorted(prod_cats - trans_cats)
    extra_in_trans = sorted(trans_cats - prod_cats)
    print(f"Categories in products NOT in translation ({len(missing_in_trans)}): {missing_in_trans}")
    for c in missing_in_trans:
        print(f"  - {c}: {int((prod['product_category_name']==c).sum())} products")
    print(f"Categories in translation NOT in products ({len(extra_in_trans)}): {extra_in_trans}")


def audit_relationships(tables: dict) -> None:
    section("4. RELATIONAL STRUCTURE, KEY MATCH RATES & JOIN EXPLOSION RISKS")
    cust = tables["olist_customers_dataset.csv"]
    geo = tables["olist_geolocation_dataset.csv"]
    orders = tables["olist_orders_dataset.csv"]
    items = tables["olist_order_items_dataset.csv"]
    pay = tables["olist_order_payments_dataset.csv"]
    rev = tables["olist_order_reviews_dataset.csv"]
    prod = tables["olist_products_dataset.csv"]
    sell = tables["olist_sellers_dataset.csv"]
    trans = tables["product_category_name_translation.csv"]

    pairs = [
        ("orders.customer_id -> customers.customer_id", orders["customer_id"], cust["customer_id"]),
        ("order_items.order_id -> orders.order_id", items["order_id"], orders["order_id"]),
        ("order_items.product_id -> products.product_id", items["product_id"], prod["product_id"]),
        ("order_items.seller_id -> sellers.seller_id", items["seller_id"], sell["seller_id"]),
        ("order_payments.order_id -> orders.order_id", pay["order_id"], orders["order_id"]),
        ("order_reviews.order_id -> orders.order_id", rev["order_id"], orders["order_id"]),
        ("products.product_category_name -> translation.product_category_name", prod["product_category_name"], trans["product_category_name"]),
        ("customers.customer_zip_code_prefix -> geo.geolocation_zip_code_prefix", cust["customer_zip_code_prefix"], geo["geolocation_zip_code_prefix"]),
        ("sellers.seller_zip_code_prefix -> geo.geolocation_zip_code_prefix", sell["seller_zip_code_prefix"], geo["geolocation_zip_code_prefix"]),
    ]

    for label, left, right in pairs:
        ls = set(left.dropna().unique())
        rs = set(right.dropna().unique())
        left_unmatched = len(ls - rs)
        right_unmatched = len(rs - ls)
        left_null = int(left.isna().sum())
        print(
            f"  {label}:\n"
            f"    distinct L={len(ls):,} (null rows={left_null:,}) | distinct R={len(rs):,} | "
            f"L not in R={left_unmatched:,} | R not in L={right_unmatched:,}"
        )

    # Check orders without items/payments/reviews by order_status
    print("\nOrders missing from child tables, by order_status:")
    ord_check = orders[["order_id", "order_status"]].copy()
    ord_check["no_items"] = ~ord_check["order_id"].isin(set(items["order_id"]))
    ord_check["no_payments"] = ~ord_check["order_id"].isin(set(pay["order_id"]))
    ord_check["no_reviews"] = ~ord_check["order_id"].isin(set(rev["order_id"]))
    print(
        ord_check.groupby("order_status").agg(
            total_orders=("order_id", "size"),
            no_items=("no_items", "sum"),
            no_payments=("no_payments", "sum"),
            no_reviews=("no_reviews", "sum"),
        ).to_string()
    )

    # Check repeat purchasing using customer_id vs customer_unique_id
    print("\nRepeat purchasing comparison (customer_id vs customer_unique_id):")
    ord_cust = orders.merge(cust[["customer_id", "customer_unique_id"]], on="customer_id", how="left")
    print(f"  Orders per customer_id max: {ord_cust.groupby('customer_id').size().max()}")
    cu_counts = ord_cust.groupby("customer_unique_id").size()
    print(f"  Total unique customer_unique_id: {len(cu_counts):,}")
    print(f"  Repeat customer_unique_id (>=2 orders, all statuses): {int((cu_counts >= 2).sum()):,} ({(cu_counts >= 2).mean()*100:.2f}%)")
    print("  Order count distribution per customer_unique_id (all statuses):")
    print(cu_counts.value_counts().sort_index().to_string())

    deliv = ord_cust[ord_cust["order_status"] == "delivered"]
    cu_deliv = deliv.groupby("customer_unique_id").size()
    print(f"  Unique customer_unique_id (delivered orders only): {len(cu_deliv):,}")
    print(f"  Repeat customer_unique_id (>=2 delivered orders): {int((cu_deliv >= 2).sum()):,} ({(cu_deliv >= 2).mean()*100:.2f}%)")

    # Payment vs Order Items reconciliation
    print("\nPayment vs (price + freight_value) reconciliation per order:")
    item_totals = items.groupby("order_id").agg(item_price=("price", "sum"), item_freight=("freight_value", "sum")).reset_index()
    item_totals["item_total"] = item_totals["item_price"] + item_totals["item_freight"]
    pay_totals = pay.groupby("order_id").agg(pay_total=("payment_value", "sum"), n_pay_rows=("payment_sequential", "size")).reset_index()
    rec = orders[["order_id", "order_status"]].merge(item_totals, on="order_id", how="left").merge(pay_totals, on="order_id", how="left")
    both = rec[rec["item_total"].notna() & rec["pay_total"].notna()].copy()
    both["diff"] = (both["pay_total"] - both["item_total"]).round(2)
    print(f"  Orders present in BOTH items & payments: {len(both):,}")
    print(f"  Exact match (diff == 0): {int((both['diff'] == 0).sum()):,}")
    print(f"  Within R$ 0.01 (|diff| <= 0.01): {int((both['diff'].abs() <= 0.01).sum()):,}")
    print(f"  Mismatch > R$ 0.01 (|diff| > 0.01): {int((both['diff'].abs() > 0.01).sum()):,}")
    print(f"  Max positive diff (pay > items): R$ {both['diff'].max():,.2f}")
    print(f"  Max negative diff (pay < items): R$ {both['diff'].min():,.2f}")
    print(f"  Net sum(pay_total - item_total) on matched orders: R$ {both['diff'].sum():,.2f}")

    # Demonstrate naive join multiplication (ACTUAL measured row counts & sums!)
    print("\nMeasured Join Multiplication Demonstration:")
    print(f"  orders alone: {len(orders):,} rows")
    j_oi = orders.merge(items, on="order_id", how="inner")
    print(f"  orders INNER JOIN order_items: {len(j_oi):,} rows | sum(price) = R$ {j_oi['price'].sum():,.2f}")
    j_oip = j_oi.merge(pay, on="order_id", how="inner")
    print(
        f"  (orders + order_items) INNER JOIN order_payments: {len(j_oip):,} rows | "
        f"sum(price) = R$ {j_oip['price'].sum():,.2f} (inflated by R$ {j_oip['price'].sum() - j_oi['price'].sum():,.2f}) | "
        f"sum(payment_value) = R$ {j_oip['payment_value'].sum():,.2f} (true pay total = R$ {pay['payment_value'].sum():,.2f})"
    )
    j_oipr = j_oip.merge(rev[["order_id", "review_id"]], on="order_id", how="inner")
    print(
        f"  (orders + items + payments) INNER JOIN order_reviews: {len(j_oipr):,} rows | "
        f"sum(price) = R$ {j_oipr['price'].sum():,.2f}"
    )

    # Geolocation multiplicity check
    geo_mult = geo.groupby("geolocation_zip_code_prefix").size()
    print(
        f"\nGeolocation rows per zip prefix: min={geo_mult.min()}, median={geo_mult.median():.0f}, "
        f"mean={geo_mult.mean():.2f}, max={geo_mult.max():,}"
    )
    cust_geo_rows = cust[["customer_id", "customer_zip_code_prefix"]].merge(
        geo[["geolocation_zip_code_prefix"]],
        left_on="customer_zip_code_prefix",
        right_on="geolocation_zip_code_prefix",
        how="inner",
    )
    print(f"If joining customers ({len(cust):,}) directly to raw geolocation ({len(geo):,}): {len(cust_geo_rows):,} rows!")

    # Seller concentration quick check (structural feasibility, not deep analysis)
    item_deliv = items.merge(orders[["order_id", "order_status"]], on="order_id", how="inner")
    print(f"\nDelivered order items count: {int((item_deliv['order_status']=='delivered').sum()):,}")
    print(f"Delivered GMV (price only): R$ {item_deliv.loc[item_deliv['order_status']=='delivered', 'price'].sum():,.2f}")


def main() -> None:
    tables = load_all_tables()
    audit_basic_profiles(tables)
    audit_dates(tables)
    audit_suspicious_values(tables)
    audit_relationships(tables)


if __name__ == "__main__":
    main()
