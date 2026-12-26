# 06 — Data Cleaning & Preparation Report

> **Phase:** 2 — Data Cleaning and Preparation  
> **Script:** [`scripts/02_data_cleaning.py`](../scripts/02_data_cleaning.py) (reproducible, runnable from project root)  
> **Input Folder:** `data/raw/` (100% untouched — verified via SHA-256 checksums before and after execution)  
> **Output Folder:** `data/processed/` (9 cleaned UTF-8 CSVs without BOM)  
> **Validation Status:** **28 / 28 checks PASSED | 0 FAILED**

---

## 1. Original vs. Cleaned Row Counts & Column Counts

| # | Raw File | Original Rows | Cleaned File | Cleaned Rows | Rows Changed | Clean Cols | Reason for Row Change |
|---|---|---:|---|---:|---:|---:|---|
| 1 | `olist_customers_dataset.csv` | 99,441 | `customers_clean.csv` | 99,441 | 0 | 5 | None — all rows preserved |
| 2 | `olist_geolocation_dataset.csv` | 1,000,163 | `geolocation_clean.csv` | **19,011** | **-981,152** | 10 | Deduplicated & aggregated to 1 centroid per valid 5-char ZIP prefix |
| 3 | `olist_orders_dataset.csv` | 99,441 | `orders_clean.csv` | 99,441 | 0 | 17 | None — lifecycle anomalies flagged, not dropped |
| 4 | `olist_order_items_dataset.csv` | 112,650 | `order_items_clean.csv` | 112,650 | 0 | 9 | None — outliers & zero freight flagged |
| 5 | `olist_order_payments_dataset.csv` | 103,886 | `order_payments_clean.csv` | 103,886 | 0 | 8 | None — undefined/zero/invalid rows flagged |
| 6 | `olist_order_reviews_dataset.csv` | 99,224 | `order_reviews_clean.csv` | 99,224 | 0 | 13 | None — duplicates & date anomalies flagged |
| 7 | `olist_products_dataset.csv` | 32,951 | `products_clean.csv` | 32,951 | 0 | 13 | None — missing categories labeled `'unknown'` & flagged |
| 8 | `olist_sellers_dataset.csv` | 3,095 | `sellers_clean.csv` | 3,095 | 0 | 7 | None — raw city retained alongside cleaned city |
| 9 | `product_category_name_translation.csv` | 71 | `product_category_name_translation_clean.csv` | 71 | 0 | 2 | None — BOM stripped, no rows invented |

**Core Table Data Preservation:** **8 out of 8** core transaction/dimension tables retain **100.00%** of their original rows. Zero financial values were dropped or altered.

---

## 2. Missing Values: Before vs. After

| Dataset | Column | Missing Before | Missing After | Action Taken |
|---|---|---:|---:|---|
| `customers` | All columns | 0 | 0 | — |
| `geolocation` | All columns | 0 | 0 | — |
| `orders` | `order_approved_at` | 160 | 160 | Preserved as null; 14 `delivered` rows flagged (`is_delivered_missing_approved_at`) |
| `orders` | `order_delivered_carrier_date` | 1,783 | 1,783 | Preserved as null; 2 `delivered` rows flagged (`is_delivered_missing_carrier_date`) |
| `orders` | `order_delivered_customer_date` | 2,965 | 2,965 | Preserved as null; 8 `delivered` rows flagged (`is_delivered_missing_date`) |
| `order_items` | All columns | 0 | 0 | — |
| `order_payments` | All columns | 0 | 0 | — |
| `order_reviews` | `review_comment_title` | 87,656 | **87,658** | +2 whitespace-only strings converted to true null; flagged via `has_comment_title` |
| `order_reviews` | `review_comment_message` | 58,247 | **58,274** | +27 whitespace-only strings converted to true null; flagged via `has_comment_message` |
| `products` | `product_category_name` | 610 | **0** | Filled with `'unknown'` placeholder + flagged `is_category_missing = True` (preserves `R$ 179,535.28` GMV) |
| `products` | `product_name_length` *(was `lenght`)* | 610 | 610 | Preserved as nullable integer (`Int64`) — no fake values imputed |
| `products` | `product_description_length` *(was `lenght`)* | 610 | 610 | Preserved as nullable integer (`Int64`) |
| `products` | `product_photos_qty` | 610 | 610 | Preserved as nullable integer (`Int64`) |
| `products` | `product_weight_g`, `length`, `height`, `width` | 2 each | 2 each | Preserved as nullable integer (`Int64`); flagged `is_dimensions_missing = True` |
| `sellers` | All columns | 0 | 0 | 2 invalid city entries (`04482255`, `vendas@creditparts.com.br`) set to `'unknown'` (raw text preserved in `seller_city_raw`) |
| `translation` | All columns | 0 | 0 | — |

---

## 3. Duplicates Handled & Geolocation Lookup Method

- **Exact duplicates in the 8 core tables:** **0** found, **0** removed.
- **Duplicate `review_id` (1,603 rows / 789 IDs) & multi-review `order_id` (1,098 rows / 547 orders):** **All preserved** because neither column is unique alone, and the true composite key `(review_id, order_id)` has 0 duplicates. Flagged via `is_shared_review_id` and `is_multi_review_order`.
- **Geolocation step-by-step deduplication & aggregation (1,000,163 → 19,011 rows):**
  1. Dropped **261,831** raw exact duplicate rows → **738,332** rows.
  2. Normalized `geolocation_city` (lowercase, ASCII accent removal, space collapse) and dropped **17,838** extra duplicates created solely by accent/casing differences → **720,494** rows.
  3. Filtered out **27** unique invalid coordinate rows outside the Brazil bounding box (`lat: [-34.0, 6.0]`, `lng: [-75.0, -32.0]`, which intentionally **retains valid island territory Fernando de Noronha `53990`**) → **720,467** valid unique coordinate rows.
  4. Aggregated to **one row per 5-character `geolocation_zip_code_prefix`** using:
     - **Median** `geolocation_lat` and `geolocation_lng` *(chosen over mean because the median resists local coordinate outliers)*, rounded to 6 decimals.
     - **Mode** (most frequent) normalized `geolocation_city` and `geolocation_state` with alphabetical tie-breaking for 100% reproducibility.
     - Added audit columns: `sample_point_count`, `distinct_state_count`, `distinct_city_count`, `had_multiple_states` (**8** zips resolved), and `had_multiple_city_names` (**546** zips resolved after text normalization).

---

## 4. Data Type, Header & Formatting Corrections

- **ZIP Code Prefixes (3 tables):** Read and written as **5-character zero-padded strings** (`customer_zip_code_prefix`: 23,995 leading-zero rows; `seller_zip_code_prefix`: 1,027 leading-zero rows; `geolocation_zip_code_prefix`: 4,354 unique leading-zero zips). *Reminder: CSV files do not store data types—always read ZIP columns as `str` in pandas or `CHAR(5)/VARCHAR(5)` in PostgreSQL/Power BI.*
- **Datetime Conversions:**
  - `orders_clean`: All 5 timestamp columns parsed to `datetime64[ns]` (`0` new `NaT` introduced).
  - `order_items_clean`: `shipping_limit_date` parsed to `datetime64[ns]`.
  - `order_reviews_clean`: `review_creation_date` and `review_answer_timestamp` parsed to `datetime64[ns]`.
- **Integer Columns (`products_clean`):** 7 count/dimension columns cast to pandas nullable integer (`Int64`), exporting clean whole numbers (e.g., `40` instead of `40.0`) with blanks for nulls.
- **Misspelled Raw Headers Fixed (`products_clean`):** `product_name_lenght` → `product_name_length`; `product_description_lenght` → `product_description_length`.
- **Monetary Rounding:** `price`, `freight_value`, and `payment_value` rounded consistently to 2 decimals.
- **Text Standardization:** Trimmed whitespace, lowercased city/category/status/payment strings, stripped Portuguese accents on city/category names, uppercased 2-letter state codes.
- **Seller City Cleaning:** Unique `seller_city` values dropped from **611 → 590** after accent/slash/state-suffix cleanup; original values preserved in `seller_city_raw`. **18** rows flagged via `is_seller_city_cleaned_or_suspect` (**2** set to `'unknown'`: `04482255` and `vendas@creditparts.com.br`).
- **UTF-8 BOM Removed:** `product_category_name_translation.csv` read with `utf-8-sig` and saved as clean BOM-free `utf-8`.

---

## 5. Records Excluded & Anomaly Flags Created

### Excluded Records (Geolocation ONLY)
- **261,831** raw exact duplicate rows + **17,838** accent/casing duplicate rows (collapsed during deduplication).
- **27** unique invalid out-of-Brazil coordinate rows (`lat` outside `[-34, 6]` or `lng` outside `[-75, -32]`).
  - **4 ZIP prefixes lost all coordinates** because *every* raw point for those ZIPs was outside Brazil:
    - `18243` (raw coords `28.01, -15.54` — Canary Islands)
    - `78131` (raw coords `38.82, -9.39` — Portugal)
    - `83252` (raw coords `42.18, -8.72` — Spain; **1 customer row** unmatched as a result: `customer_id = 948b29e24216a05fea13a18d8db45ea5`)
    - `95130` (raw coords `14.59, 121.11` — Philippines)

### Preserved & Flagged Anomalies (Zero Rows Dropped!)
- **`orders_clean.csv`:** `is_delivered_missing_date` (8), `is_delivered_missing_carrier_date` (2), `is_delivered_missing_approved_at` (14), `is_canceled_with_delivery_date` (6), `is_carrier_before_purchase` (166), `is_carrier_before_approved` (1,359), `is_delivered_before_carrier` (23), `has_lifecycle_anomaly` (**1,411** unique orders), `is_core_window` (**99,092** orders inside `2017-01-01` to `2018-08-31`).
- **`order_items_clean.csv`:** `is_shipping_limit_outlier` (**4** rows in 2020 for 2017 orders), `is_zero_freight` (**383** rows).
- **`order_payments_clean.csv`:** `is_payment_type_undefined` (**3** canceled rows), `is_zero_payment_value` (**9** rows), `is_invalid_installments` (**2** credit card rows with `0` installments).
- **`order_reviews_clean.csv`:** `has_comment_title` (11,566 True), `has_comment_message` (40,950 True), `is_shared_review_id` (1,603), `is_multi_review_order` (1,098), `is_review_before_purchase` (74), `is_review_before_delivery` (8,320).
- **`products_clean.csv`:** `is_category_missing` (610), `is_category_untranslated` (13), `is_weight_zero` (4), `is_dimensions_missing` (2).
- **`sellers_clean.csv`:** `is_seller_city_cleaned_or_suspect` (18), `is_seller_city_unknown` (2).

---

## 6. Cleaning Assumptions

1. **Median coordinate = representative ZIP centroid:** Valid Brazilian coordinate samples cluster around the ZIP area; median minimizes bias from local outliers without needing external geocoding APIs.
2. **Mode state/city resolves conflicting ZIP tags:** For the 8 ZIPs with conflicting states (e.g., 178× SP vs. 1× AC), majority vote reflects the true state.
3. **Wider Brazil bounding box (`[-34, 6]`, `[-75, -32]`):** Preserves legitimate island territory (Fernando de Noronha, `53990`) while excluding clearly errant global coordinates.
4. **No imputation of financial, date, or product measurement values:** Imputing missing delivery dates or fake product weights would distort SLA and logistics metrics.
5. **No invented translations:** Only the 71 authentic mappings in `product_category_name_translation.csv` are kept; untranslated categories remain flagged rather than guessed.
6. **Conservative `seller_city` normalization:** Shorthands like `sp` and `sbc` are kept as-is and flagged rather than silently guessed; pure digits/emails become `'unknown'`.

---

## 7. Remaining Limitations (Carry Forward to Analysis)

- **1 delivered order missing from `order_payments`** (`bfbd0f9bdef84302105ad712db648a6c`, `2016-09-15`) — cannot be resolved without source payment logs.
- **303 orders** with `|sum(payment_value) - sum(price + freight)| > R$ 0.01` — unexplained difference (net `+R$ 2,870.39`).
- **279 customer rows** and **7 seller rows** lack a matching valid centroid in `geolocation_clean.csv` (use state/city for complete coverage, ZIP lat/lng only for maps).
- **2 untranslated product categories** (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos` — 13 products, 24 order items, `R$ 5,514.48` GMV).
- **1,411 orders** with lifecycle anomalies remain in `orders_clean.csv` and must be filtered/handled explicitly when computing SLA/lead-time KPIs.
- **Dataset-level analytical gaps** (no COGS/profit, no discounts/promos, no clickstream funnel, low ~3.00% repeat rate with 922 `<24h` gaps) remain as documented in [`05_analytical_feasibility.md`](05_analytical_feasibility.md).

---

## 8. Validation Results (28 / 28 PASSED)

- **Raw CSV integrity (SHA-256):** PASS — all 9 raw files byte-for-byte unchanged.
- **Clean CSV reload & BOM check:** PASS — 9/9 reloaded with exact row counts, 0 BOMs.
- **Primary keys unique & non-null:** PASS — all 9 tables validated (including `geolocation_clean` on `geolocation_zip_code_prefix`).
- **ZIP code leading zeros preserved:** PASS — `customers`: 23,995; `sellers`: 1,027; `geolocation`: 4,354 unique leading-zero zips; 100% length 5.
- **Financial sums unchanged:** PASS — `price` = `R$ 13,591,643.70`, `freight_value` = `R$ 2,251,909.54`, `payment_value` = `R$ 16,008,872.12`.
- **Zero accidental row loss on core tables:** PASS — 8/8 core tables match raw row counts exactly.
- **Referential integrity & safe geolocation join:** PASS — 0 orphan FKs; joining `customers` to `geolocation_clean` yields **99,441** rows (no explosion!); joining `sellers` yields **3,095** rows.
- **Brazil bounding box check:** PASS — `lat [-33.6907, 4.4784]`, `lng [-72.9094, -32.4129]`.
