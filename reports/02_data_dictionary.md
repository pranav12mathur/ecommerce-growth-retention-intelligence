# 02 — Data Dictionary

> **Purpose:** Plain-English reference of every table and column across all 9 raw CSV files, distinguishing **raw pandas-inferred types** from **recommended logical types** for future PostgreSQL/Power BI modeling.  
> **Note:** Currency values are in **Brazilian Reais (`R$`)** based on the Brazilian state/city/zip structure observed in the dataset (observed fact: all 27 Brazilian state codes are present; assumption/domain context: Olist operates in Brazil in BRL).

---

## Beginner Glossary of Key Terms Used Below

- **Grain:** What *one single row* in a table represents (e.g., "one order", "one item inside an order", "one payment transaction"). Always check the grain before calculating averages or sums!
- **Primary Key (PK):** A column (or combination of columns) that uniquely identifies every row in a table and is never null.
- **Composite Key:** A Primary Key made by combining *two or more* columns together when no single column is unique.
- **Foreign Key (FK):** A column in one table that references the Primary Key of another table to link them together.
- **Unique non-null count:** How many distinct values exist in a column, ignoring blanks/nulls.

---

## 1. `olist_customers_dataset.csv`
**Grain:** One row per **order-specific customer record** (effectively one row per order, NOT one row per person).

| Column | Raw Type | Recommended Type | Key Role | Null % | Description & Observed Notes |
|---|---|---|---|---:|---|
| `customer_id` | object | TEXT / VARCHAR(32) | **PK** | 0.00% | System-generated ID created **per order** (99,441 unique = 99,441 orders). **Do NOT use for repeat-purchase analysis.** |
| `customer_unique_id` | object | TEXT / VARCHAR(32) | Natural Person ID | 0.00% | Persistent ID identifying the **actual customer** across multiple orders (96,096 unique). **Use this for retention & repeat analysis.** |
| `customer_zip_code_prefix` | int64 | **CHAR(5)** / TEXT | FK (non-unique ref) | 0.00% | First 5 digits of Brazilian postal code (CEP). Raw CSV has 5 digits; reading as `int64` drops leading zeros on 23,995 rows. |
| `customer_city` | object | TEXT | Attribute | 0.00% | Lowercase city name without accents (4,119 unique). |
| `customer_state` | object | CHAR(2) | Attribute | 0.00% | Two-letter Brazilian state code (27 unique — all 26 states + DF). |

---

## 2. `olist_geolocation_dataset.csv`
**Grain:** One row per **sampled coordinate observation** for a Brazilian zip code prefix (noisy raw lookup table; **no unique key**).

| Column | Raw Type | Recommended Type | Key Role | Null % | Description & Observed Notes |
|---|---|---|---|---:|---|
| `geolocation_zip_code_prefix` | int64 | **CHAR(5)** / TEXT | Lookup Key (many rows/zip) | 0.00% | First 5 digits of CEP (19,015 unique; 245,733 rows start with `0`). |
| `geolocation_lat` | float64 | DOUBLE PRECISION | Measure/Coord | 0.00% | Latitude coordinate (range: `-36.61` to `45.07`; includes invalid coordinates outside Brazil). |
| `geolocation_lng` | float64 | DOUBLE PRECISION | Measure/Coord | 0.00% | Longitude coordinate (range: `-101.47` to `121.11`; includes invalid coordinates outside Brazil). |
| `geolocation_city` | object | TEXT | Attribute | 0.00% | City name (8,011 unique; **includes accents/non-ASCII** in 73,459 rows, causing spelling mismatches). |
| `geolocation_state` | object | CHAR(2) | Attribute | 0.00% | Two-letter state code (27 unique; 8 zip prefixes map to >1 state!). |

---

## 3. `olist_orders_dataset.csv`
**Grain:** One row per **customer order**.

| Column | Raw Type | Recommended Type | Key Role | Null % | Description & Observed Notes |
|---|---|---|---|---:|---|
| `order_id` | object | TEXT / VARCHAR(32) | **PK** | 0.00% | Unique identifier of each order (99,441 unique). |
| `customer_id` | object | TEXT / VARCHAR(32) | **FK** → `customers` | 0.00% | Links order to its order-specific customer record (1:1). |
| `order_status` | object | TEXT | Attribute | 0.00% | Lifecycle status (8 values: `delivered`, `shipped`, `canceled`, `unavailable`, `invoiced`, `processing`, `created`, `approved`). |
| `order_purchase_timestamp` | object | TIMESTAMP | Event Time | 0.00% | When the customer placed the order (`2016-09-04` to `2018-10-17`). |
| `order_approved_at` | object | TIMESTAMP | Event Time | 0.16% | When payment was approved (160 nulls, mostly `canceled`/`created`, plus 14 `delivered`). |
| `order_delivered_carrier_date` | object | TIMESTAMP | Event Time | 1.79% | When order was handed to logistics carrier (1,783 nulls; includes 2 `delivered`). |
| `order_delivered_customer_date` | object | TIMESTAMP | Event Time | 2.98% | Actual delivery timestamp to customer (2,965 nulls; includes 8 `delivered`). |
| `order_estimated_delivery_date` | object | TIMESTAMP / DATE | SLA Target | 0.00% | Promised estimated delivery date shown to customer (all times at `00:00:00`). |

---

## 4. `olist_order_items_dataset.csv`
**Grain:** One row per **individual item line within an order** (if a customer buys 2 identical units of the same product, it appears as 2 rows with `order_item_id = 1` and `2`).

| Column | Raw Type | Recommended Type | Key Role | Null % | Description & Observed Notes |
|---|---|---|---|---:|---|
| `order_id` | object | TEXT / VARCHAR(32) | **PK (part 1)**, **FK** → `orders` | 0.00% | Order ID (98,666 unique orders; 775 orders have no rows here). |
| `order_item_id` | int64 | INTEGER | **PK (part 2)** | 0.00% | Sequential item number inside an order (1 to 21). |
| `product_id` | object | TEXT / VARCHAR(32) | **FK** → `products` | 0.00% | Product purchased (32,951 unique; 100% match to `products`). |
| `seller_id` | object | TEXT / VARCHAR(32) | **FK** → `sellers` | 0.00% | Seller fulfilling this specific line item (3,095 unique; 100% match to `sellers`). |
| `shipping_limit_date` | object | TIMESTAMP | SLA Target | 0.00% | Deadline for seller to hand item to carrier (max `2020-04-09` — suspicious future outlier). |
| `price` | float64 | NUMERIC(10,2) | Measure | 0.00% | Item price charged (excl. freight). Range: `0.85` to `6,735.00`. Total: `R$ 13,591,643.70`. |
| `freight_value` | float64 | NUMERIC(10,2) | Measure | 0.00% | Shipping fee allocated to this item. Range: `0.00` to `409.68` (383 zeros). Total: `R$ 2,251,909.54`. |

---

## 5. `olist_order_payments_dataset.csv`
**Grain:** One row per **payment transaction/method used on an order** (an order paid with a voucher + credit card has 2 rows).

| Column | Raw Type | Recommended Type | Key Role | Null % | Description & Observed Notes |
|---|---|---|---|---:|---|
| `order_id` | object | TEXT / VARCHAR(32) | **PK (part 1)**, **FK** → `orders` | 0.00% | Order ID (99,440 unique; 1 delivered order missing here!). |
| `payment_sequential` | int64 | INTEGER | **PK (part 2)** | 0.00% | Sequence number for split payments on the same order (1 to 29). |
| `payment_type` | object | TEXT | Attribute | 0.00% | Method: `credit_card`, `boleto`, `voucher`, `debit_card`, `not_defined` (3 canceled rows). |
| `payment_installments` | int64 | INTEGER | Attribute | 0.00% | Number of monthly installments chosen (0 to 24; 2 `credit_card` rows have `0`). |
| `payment_value` | float64 | NUMERIC(10,2) | Measure | 0.00% | Amount paid in this transaction. Range: `0.00` to `13,664.08` (9 zeros). Total: `R$ 16,008,872.12`. |

---

## 6. `olist_order_reviews_dataset.csv`
**Grain:** One row per **review–order link** (because a single `review_id` can be duplicated across multiple orders, and a single `order_id` can receive multiple reviews).

| Column | Raw Type | Recommended Type | Key Role | Null % | Description & Observed Notes |
|---|---|---|---|---:|---|
| `review_id` | object | TEXT / VARCHAR(32) | **PK (part 1)** | 0.00% | Review survey ID (98,410 unique; **not unique alone** — 789 IDs repeat across orders). |
| `order_id` | object | TEXT / VARCHAR(32) | **PK (part 2)**, **FK** → `orders` | 0.00% | Order reviewed (98,673 unique; 547 orders have >1 review). |
| `review_score` | int64 | SMALLINT | Measure | 0.00% | Customer rating from `1` (worst) to `5` (best). |
| `review_comment_title` | object | TEXT | Optional Text | **88.34%** | Short review headline (optional; mostly null + 2 whitespace-only). |
| `review_comment_message` | object | TEXT | Optional Text | **58.70%** | Free-text Portuguese review comment (optional; + 27 whitespace-only). |
| `review_creation_date` | object | DATE / TIMESTAMP | Event Time | 0.00% | Date the review survey was sent (all times `00:00:00`). |
| `review_answer_timestamp` | object | TIMESTAMP | Event Time | 0.00% | When the customer submitted their review answer. |

---

## 7. `olist_products_dataset.csv`
**Grain:** One row per **distinct product SKU** (`product_id`).

| Column | Raw Type | Recommended Type | Key Role | Null % | Description & Observed Notes |
|---|---|---|---|---:|---|
| `product_id` | object | TEXT / VARCHAR(32) | **PK** | 0.00% | Unique product identifier (32,951 unique). |
| `product_category_name` | object | TEXT | **FK** → `translation` | 1.85% | Portuguese category name (73 unique; 610 nulls; 2 categories lack English translations). |
| `product_name_lenght` | float64 | INTEGER | Attribute | 1.85% | Character count of product name (**raw header typo: `lenght`**). Range: 5–76. |
| `product_description_lenght` | float64 | INTEGER | Attribute | 1.85% | Character count of product description (**raw header typo: `lenght`**). Range: 4–3,992. |
| `product_photos_qty` | float64 | INTEGER | Attribute | 1.85% | Number of product listing photos. Range: 1–20. |
| `product_weight_g` | float64 | INTEGER | Attribute | 0.01% | Product weight in grams (2 nulls; 4 zeros). Range: 0–40,425. |
| `product_length_cm` | float64 | INTEGER | Attribute | 0.01% | Package length in cm (2 nulls). Range: 7–105. |
| `product_height_cm` | float64 | INTEGER | Attribute | 0.01% | Package height in cm (2 nulls). Range: 2–105. |
| `product_width_cm` | float64 | INTEGER | Attribute | 0.01% | Package width in cm (2 nulls). Range: 6–118. |

---

## 8. `olist_sellers_dataset.csv`
**Grain:** One row per **marketplace seller**.

| Column | Raw Type | Recommended Type | Key Role | Null % | Description & Observed Notes |
|---|---|---|---|---:|---|
| `seller_id` | object | TEXT / VARCHAR(32) | **PK** | 0.00% | Unique seller identifier (3,095 unique). |
| `seller_zip_code_prefix` | int64 | **CHAR(5)** / TEXT | FK (non-unique ref) | 0.00% | First 5 digits of seller CEP (2,246 unique; 1,027 rows start with `0`). |
| `seller_city` | object | TEXT | Attribute | 0.00% | Seller city text (611 unique; **18 strings contain digits, slashes, or state labels**). |
| `seller_state` | object | CHAR(2) | Attribute | 0.00% | Two-letter Brazilian state code (23 unique; AC, AM, BA, CE, DF, ES, GO, MA, MG, MS, MT, PA, PB, PE, PI, PR, RJ, RN, RO, RS, SC, SE, SP). |

---

## 9. `product_category_name_translation.csv`
**Grain:** One row per **product category translation mapping**.

| Column | Raw Type | Recommended Type | Key Role | Null % | Description & Observed Notes |
|---|---|---|---|---:|---|
| `product_category_name` | object | TEXT | **PK** | 0.00% | Portuguese category name (71 unique). File contains **UTF-8 BOM**. |
| `product_category_name_english` | object | TEXT | Alternate Key | 0.00% | English category name (71 unique). Missing translations for 2 product categories (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`). |
