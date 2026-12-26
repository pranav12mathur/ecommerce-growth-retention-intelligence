# Analytical Methodology

## 1. Phase-by-Phase Engineering Approach
1. **Data Understanding & Audit (`scripts/01_data_audit.py`)**: Profiled all 9 raw CSVs read-only (row counts, nulls, exact duplicates, PK/FK candidates, chronological checks, domain outliers).
2. **Reproducible Cleaning (`scripts/02_data_cleaning.py`)**:
   - **Geolocation**: Deduplicated 261,831 exact duplicates + 17,838 normalization duplicates; filtered 27 invalid out-of-Brazil points (preserving Fernando de Noronha `53990`); aggregated to 19,011 ZIP centroids using **median** lat/lng and **mode** city/state (alphabetical tie-break).
   - **ZIP Leading Zeros**: Preserved as 5-character zero-padded strings (`CHAR(5)` in PostgreSQL).
   - **Anomaly Preservation**: Kept valid business rows and added explicit boolean flags (e.g., `has_lifecycle_anomaly`, `is_review_before_delivery`, `is_category_missing`) instead of silently dropping records.
   - **Raw Integrity**: Verified via SHA-256 checksums before and after cleaning.
3. **Dimensional Warehousing (`sql/01`–`05`)**: Separated `staging`, `warehouse` (5 dims, 4 facts), and `analytics` (9 pre-aggregated views).
4. **Statistical Validation (`analysis/03_delivery_satisfaction_analysis.py`)**:
   - Nonparametric **Mann–Whitney U** test (review scores are ordinal 1–5 and heavily skewed) with rank-biserial effect size (`r_rb`).
   - **Two-proportion z-test** + 95% unpooled Wald CI comparing 1–2★ share between On-Time and Late orders.
   - **Spearman rank correlation** between delay days and review score.
   - **Sensitivity check** excluding pre-delivery reviews (`is_review_before_delivery = TRUE`) to expose survey-timing bias.
5. **Cross-Tool Reconciliation**: Independent validation across PostgreSQL SQL, Python, Microsoft Excel (`1,195` recalculated formulas), and Power BI (`Page 7` live DAX checks).

## 2. Core Analytical Definitions
- **Merchandise Revenue**: `SUM(price)` (excludes freight).
- **Freight Revenue**: `SUM(freight_value)`.
- **GMV**: `SUM(price + freight_value)`.
- **Payment Value**: `SUM(payment_value)` (recorded payment, NOT profit).
- **Delivery SLA**: Calendar-date comparison (`delivered_date::DATE <= estimated_date::DATE`).
- **Repeat Purchase Rate**: Unique `customer_unique_id` with `>=2` delivered orders ÷ total unique delivered customers (reported both **raw** and **`>=24h` multi-day sensitivity**).
- **Core Window**: `2017-01-01` through `2018-08-31` inclusive (20 complete operating months).
