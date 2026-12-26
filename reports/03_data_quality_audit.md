# 03 — Data Quality Audit

> **Strict Rule Applied:** Raw CSVs were **never modified or cleaned**. Below we explicitly distinguish:
> - **Expected / Business-Valid Missingness** (e.g., an unshipped order naturally has no delivery date) vs. **Invalid / Suspicious Data** (e.g., delivered before shipped, or Brazilian coordinates located in Europe/North America).
> - **Observed Facts** (calculated directly from the data) vs. **Assumptions / Hypotheses** (possible causes to verify later).

---

## Summary of Severity

| Severity | Issue | Table(s) | Exact Scale | Business Impact |
|---|---|---|---|---|
| **Critical** | Uniqueness / Duplicate trap in Geolocation | `geolocation` | **261,831 exact dup rows (26.18%)**; max **1,146 rows/zip**; joining to customers produces **15,083,455 rows** | Crashes/bloats dashboards, distorts maps & distance calculations |
| **Critical** | Misleading customer ID & ultra-low / short-gap repeat orders | `customers`, `orders` | `customer_id` gives **0% repeat**; `customer_unique_id` gives **3.00% delivered repeat** (2,801 buyers), and **922 of 3,120 gaps are <24h** | Using wrong ID destroys retention; unexamined <24h gaps overstate true retention |
| **High** | Chronological & lifecycle timestamp violations | `orders`, `reviews`, `order_items` | **1,359** carrier < approved; **166** carrier < purchase; **23** delivered < carrier; **8,320** review < delivered; **74** review < purchase; max `shipping_limit_date` = **2020-04-09** | Negative lead times/delivery durations if unguarded |
| **High** | Unmatched & inconsistent records across core tables | `orders`, `items`, `payments`, `products`, `translation` | **1 delivered order** missing payment; **8 delivered orders** missing delivery date; **6 canceled orders** *have* delivery dates; **610 products** missing category (**R$ 179,535.28 GMV**); **2 categories** untranslated | Minor KPI discrepancies across tables; unmapped revenue |
| **Medium** | Text, formatting, & outlier anomalies | `geolocation`, `sellers`, `customers`, `products`, `payments` | **31 coords** clearly outside Brazil; **8 zips** >1 state; **18 messy `seller_city`** values; leading zeros lost as `int64`; **4 zero-weight products**; **303 payment mismatches > R$ 0.01**; header typos (`lenght`) | Broken zip joins, dirty filters, mislabeled cities, subtle revenue diffs |

---

## 1. Missing Data (Expected vs. Invalid)

### A. Expected / Business-Valid Missingness (Do NOT blindly drop or impute!)
| Table | Column | Missing Count | Missing % | Observed Evidence / Explanation |
|---|---|---:|---:|---|
| `orders` | `order_approved_at` | 160 | 0.16% | Mostly `canceled` (141) and `created` (5) orders that never completed payment. |
| `orders` | `order_delivered_carrier_date` | 1,783 | 1.79% | Mostly `unavailable` (609), `canceled` (550), `invoiced` (314), `processing` (301), `created` (5), `approved` (2). |
| `orders` | `order_delivered_customer_date` | 2,965 | 2.98% | Mostly `shipped` (1,107), `canceled` (619), `unavailable` (609), `invoiced` (314), `processing` (301), `created` (5), `approved` (2). |
| `order_reviews` | `review_comment_title` | 87,656 | 88.34% | Optional field; customers can submit a 1–5 star rating without writing a title. (+2 whitespace-only strings.) |
| `order_reviews` | `review_comment_message` | 58,247 | 58.70% | Optional field; many buyers leave only a star score. (+27 whitespace-only strings.) |

### B. Suspicious / Unexpected Missingness (Requires documented handling rule in Phase 2)
| Table | Issue | Exact Count | Impact / Details |
|---|---|---:|---|
| `orders` | `order_status == 'delivered'` but missing `order_delivered_customer_date` | **8 orders** | Cannot calculate delivery time or SLA for these 8 delivered orders. Sample: `2d1e2d5bf4dc7227b3bfebb81328c15f`, `f5dd62b788049ad9fc0526e3ad11a097`, `2ebdfc4f15f23b91474edf87475f108e`. |
| `orders` | `order_status == 'delivered'` but missing `order_delivered_carrier_date` | **2 orders** | Status says delivered, but carrier handoff timestamp is blank. |
| `orders` | `order_status == 'delivered'` but missing `order_approved_at` | **14 orders** | Status says delivered, but payment approval timestamp is blank. |
| `orders` → `payments` | `order_status == 'delivered'` with **0 rows in `order_payments`** | **1 order** | Order `bfbd0f9bdef84302105ad712db648a6c` (`2016-09-15 12:16:38`). |
| `products` | Missing `product_category_name`, `name_lenght`, `description_lenght`, `photos_qty` | **610 products** (1.85%) | Affects **1,603 order items (1.42%)** and **R$ 179,535.28** in item price GMV. |
| `products` | Missing `product_weight_g`, `length_cm`, `height_cm`, `width_cm` | **2 products** (0.01%) | Physical dimensions missing. |
| `translation` | Product categories absent from English lookup | **2 categories** | `pc_gamer` (3 products) & `portateis_cozinha_e_preparadores_de_alimentos` (10 products); affects **24 order items**, **R$ 5,514.48** GMV. |
| `customers` → `geolocation` | Customer zip prefixes not found in geolocation | **157 zip prefixes** (278 customer rows) | Unmapped if building customer lat/lng maps. |
| `sellers` → `geolocation` | Seller zip prefixes not found in geolocation | **7 zip prefixes** (7 seller rows) | Unmapped if building seller lat/lng maps. |

---

## 2. Exact Duplicates & Key Integrity Issues

- **Exact full-row duplicates:**
  - `olist_geolocation_dataset.csv`: **261,831 exact duplicate rows (26.18%)**.
  - All other 8 CSV files: **0 exact duplicate rows**.
- **Non-unique single-column keys where beginners often assume uniqueness:**
  - `order_items.order_id`: 98,666 unique across 112,650 rows (**13,984 extra rows**; 9,803 orders have >1 item, max 21 items; **1,278 orders have >1 distinct seller**; **3,236 orders have >1 distinct product**).
  - `order_payments.order_id`: 99,440 unique across 103,886 rows (**4,446 extra rows** from split payments/vouchers).
  - `order_reviews.review_id`: 98,410 unique across 99,224 rows (**789 duplicated `review_id`s**, 814 extra rows). Observed fact: **0** duplicated `review_id`s have conflicting `review_score`s; all 789 span multiple `order_id`s (e.g., `7b606b0d57b078384f0b58eac1d41d78` links to 3 orders on `2017-02-15`).
  - `order_reviews.order_id`: 98,673 unique across 99,224 rows (**547 orders** have >1 review, 551 extra rows).
  - `geolocation.geolocation_zip_code_prefix`: 19,015 unique across 1,000,163 rows (min **1**, median **29**, mean **52.60**, max **1,146** rows per zip prefix!).

---

## 3. Invalid & Suspicious Values (Domain Checks)

### A. Timestamp & Order Lifecycle Anomalies
| Check | Count | Interpretation |
|---|---:|---|
| `order_approved_at < order_purchase_timestamp` | 0 | Clean. |
| `order_delivered_carrier_date < order_purchase_timestamp` | **166** | Invalid sequence (likely clock/timezone/manual entry error). |
| `order_delivered_carrier_date < order_approved_at` | **1,359** | Suspicious (hypothesis: carrier dispatch logged before delayed payment approval batch job, e.g., boleto or async webhook). |
| `order_delivered_customer_date < order_purchase_timestamp` | 0 | Clean. |
| `order_delivered_customer_date < order_delivered_carrier_date` | **23** | Invalid sequence (would create **negative transit days**). |
| `order_estimated_delivery_date < order_purchase_timestamp` | 0 | Clean. |
| `order_status == 'canceled'` WITH a `delivered_customer_date` | **6** | Contradictory state (possibly returned after delivery — hypothesis, not verified). |
| `review_creation_date < order_purchase_timestamp` | **74** | Invalid/suspicious (survey sent before order placed). |
| `review_creation_date < order_delivered_customer_date` | **8,320** | Important nuance: surveys sent *before* delivery (`8.4%` of reviews). Do not assume all reviews reflect post-delivery experience! |
| Reviews attached to non-delivered orders | **2,863** | Legitimate (customers can complain about delayed/canceled orders!). |
| `order_delivered_carrier_date > shipping_limit_date` | **10,423** | **Valid business signal** — seller dispatched late (seller SLA breach). |
| `shipping_limit_date` upper bound = **`2020-04-09 22:35:08`** | Outlier | Nearly 18 months after the last order in `2018-10-17` — likely data entry error or long-lead outlier to inspect in Phase 2. |

### B. Edge-Month Coverage Gap (Critical for Time-Series & Growth Trends!)
Monthly order counts show severe **partial/incomplete coverage** at both ends of the dataset:
- **2016-09:** 4 orders | **2016-10:** 324 | **2016-11:** **0 orders** | **2016-12:** 1 order
- **2017-01 to 2018-08:** 20 continuous, complete months ranging from **800** (`2017-01`) to **7,544** (`2017-11`, Black Friday spike — observed fact, peak month).
- **2018-09:** 16 orders | **2018-10:** 4 orders

*Warning:* Including `2018-09` and `2018-10` without filtering or annotating will make a growth chart look like revenue collapsed 99.8%!

### C. Geographic & Text Data Quality Issues
- **Out-of-Brazil coordinates (`geolocation`):**
  - Mainland Brazil bounding box (`lat -33.8 to 5.3`, `lng -74.0 to -34.7`): **42 rows outside**.
  - Wider Brazil box including islands (`lat -34 to 6`, `lng -75 to -32`): **31 rows clearly invalid**, with errors such as `lat=41.61, lng=-8.41` (Portugal), `lat=42.44, lng=13.82` (Italy), and `lat=29.41, lng=-98.48` (USA).
- **Inconsistent state & city mappings (`geolocation`):**
  - **8 zip prefixes** map to **>1 state** (e.g., `04011`: 178× SP, 1× AC; `21550`: 170× RJ, 1× AC).
  - **8,556 zip prefixes** have **>1 distinct city spelling**.
  - **73,459 rows** contain accented/non-ASCII city names (vs. **0** in `customers`, **8** in `sellers`).
- **Dirty `seller_city` values:** **18 unusual strings** contain digits, slashes, backslashes, or state labels, e.g., `'04482255'`, `'sp / sp'`, `'sbc/sp'`, `'auriflama/sp'`, `'rio de janeiro \\rio de janeiro'`.
- **Leading-zero truncation risk:** In raw text, *every single* zip code prefix is **5 characters long**. Reading them as `int64` strips the leading zero from **23,995 customer rows**, **1,027 seller rows**, and **245,733 geolocation rows**.

### D. Numeric, Payment, and Product Anomalies
- **Zero freight (`order_items.freight_value == 0`):** **383 rows** (could be valid free-shipping promotions — not automatically invalid).
- **Negative prices/freight/payments:** **0** (clean!).
- **Payment `not_defined`:** **3 rows**, all with `payment_value = 0.0` and all belonging to **`canceled`** orders (`4637ca...`, `00b1cb...`, `c8c528...`).
- **Zero-value payments (`payment_value == 0`):** **9 rows** total (6 `voucher`, 3 `not_defined`).
- **Zero installments (`payment_installments == 0`):** **2 rows**, both `credit_card` (suspicious — credit card normally ≥1).
- **Payment vs. Item+Freight Reconciliation:** Across **98,665 orders** present in both `order_items` and `order_payments`:
  - Exact match (`diff == 0.00`): **98,089 orders (99.42%)**
  - Within rounding tolerance (`|diff| ≤ R$ 0.01`): **98,362 orders (99.69%)**
  - Mismatch `> R$ 0.01`: **303 orders (0.31%)**; diff ranges from **-R$ 51.62** to **+R$ 182.81**; net sum(`pay_total - item_total`) = **+R$ 2,870.39**. *(Hypothesis: rounding, interest on installments, or partial adjustments not separately broken out.)*
- **Zero product weight:** **4 products** have `product_weight_g == 0` (invalid for physical shipped items).
- **Raw column name typos:** `product_name_lenght` and `product_description_lenght` (misspelled `length`).
- **UTF-8 BOM:** `product_category_name_translation.csv` starts with `\xef\xbb\xbf`.
- **Order-level status distribution** (total 99,441): `delivered` 96,478 (97.02%), `shipped` 1,107 (1.11%), `canceled` 625 (0.63%), `unavailable` 609 (0.61%), `invoiced` 314 (0.32%), `processing` 301 (0.30%), `created` 5 (0.01%), `approved` 2 (0.00%).
- **Repeat-order timing check (Delivered):** Across 3,120 gaps between consecutive delivered orders of the same `customer_unique_id`, **min = 0.0 days**, **median = 29.46 days**, **max = 608.98 days**, and **922 gaps (29.55%) are `< 24 hours`!** *(Hypothesis: split checkouts or separate seller orders, not necessarily returning customers — must be flagged and sensitivity-tested during retention analysis!)*
