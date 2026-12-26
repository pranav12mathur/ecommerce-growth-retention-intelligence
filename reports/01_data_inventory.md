# 01 — Data Inventory

> **Phase:** 1 — Data Understanding and Quality Audit  
> **Source Folder:** `data/raw/` (all 9 CSV files inspected in **read-only** mode; no raw files were modified, cleaned, or deleted)  
> **Audit Script:** [`scripts/01_data_audit.py`](../scripts/01_data_audit.py)  
> **Environment:** Python 3.14.6 | pandas 2.3.3

---

## Executive Snapshot

All 9 raw CSV files belong to the **Olist Brazilian E-Commerce marketplace** schema, covering orders placed between **2016-09-04** and **2018-10-17** (with the complete, high-volume operating window running from **2017-01 through 2018-08**, i.e., 20 full months).

| # | File Name | Size (MB) | Rows | Columns | Exact Dup Rows | Candidate Primary Key | UTF-8 BOM |
|---|---|---:|---:|---:|---:|---|---|
| 1 | `olist_customers_dataset.csv` | 8.62 | 99,441 | 5 | 0 (0.00%) | `customer_id` | No |
| 2 | `olist_geolocation_dataset.csv` | 58.44 | 1,000,163 | 5 | 261,831 (26.18%) | *None* (coordinate reference table) | No |
| 3 | `olist_orders_dataset.csv` | 16.84 | 99,441 | 8 | 0 (0.00%) | `order_id` | No |
| 4 | `olist_order_items_dataset.csv` | 14.72 | 112,650 | 7 | 0 (0.00%) | (`order_id`, `order_item_id`) | No |
| 5 | `olist_order_payments_dataset.csv` | 5.51 | 103,886 | 5 | 0 (0.00%) | (`order_id`, `payment_sequential`) | No |
| 6 | `olist_order_reviews_dataset.csv` | 13.78 | 99,224 | 7 | 0 (0.00%) | (`review_id`, `order_id`) | No |
| 7 | `olist_products_dataset.csv` | 2.27 | 32,951 | 9 | 0 (0.00%) | `product_id` | No |
| 8 | `olist_sellers_dataset.csv` | 0.17 | 3,095 | 4 | 0 (0.00%) | `seller_id` | No |
| 9 | `product_category_name_translation.csv` | 0.003 | 71 | 2 | 0 (0.00%) | `product_category_name` | **Yes** |

**Key Totals (Observed Facts):**
- **Total rows across all 9 files:** 1,550,922 (1,000,163 of which are in `geolocation` alone).
- **Total files with exact duplicate rows:** 1 (`olist_geolocation_dataset.csv`).
- **UTF-8 BOM** *(a hidden 3-byte marker at the start of a file)*: Present only in `product_category_name_translation.csv`. `pandas.read_csv()` handles it transparently, though PostgreSQL `COPY` or basic scripts should be checked during loading in a later phase.

---

## Per-Dataset Profiles & First 5 Rows

### 1. `olist_customers_dataset.csv`
- **File size:** 9,033,957 bytes (8.62 MB) | **Rows:** 99,441 | **Columns:** 5
- **Columns & pandas-inferred types:** `customer_id` (`object`), `customer_unique_id` (`object`), `customer_zip_code_prefix` (`int64` — **note:** raw text is 5 characters; 23,995 rows have leading zeros!), `customer_city` (`object`), `customer_state` (`object`)
- **Missing values:** 0 across all columns | **Exact duplicates:** 0
- **Candidate PK:** `customer_id` (99,441 unique, 0 nulls, 0 duplicates). *Not* `customer_unique_id` (96,096 unique; 3,345 extra duplicate rows representing repeat buyers).
- **Potential FKs:** `customer_zip_code_prefix` → `geolocation.geolocation_zip_code_prefix` (not unique in geolocation).

| # | customer_id | customer_unique_id | customer_zip_code_prefix | customer_city | customer_state |
|---:|---|---|---:|---|---|
| 0 | `06b8999e2fba1a1fbc88172c00ba8bc7` | `861eff4711a542e4b93843c6dd7febb0` | 14409 | franca | SP |
| 1 | `18955e83d337fd6b2def6b18a428ac77` | `290c77bc529b7ac935b93aa66c333dc3` | 9790 | sao bernardo do campo | SP |
| 2 | `4e7b3e00288586ebd08712fdd0374a03` | `060e732b5b29e8181a18229c7b0b2b5e` | 1151 | sao paulo | SP |
| 3 | `b2b6027bc5c5109e529d4dc6358b12c3` | `259dac757896d24d7702b9acbbff3f3c` | 8775 | mogi das cruzes | SP |
| 4 | `4f2d8ab171c80ec8364f7c12e35b23ad` | `345ecd01c38d18a9036ed96c73b8d066` | 13056 | campinas | SP |

*(Notice rows 1, 2, 3 lost their leading `0` when loaded as integers — raw values are `09790`, `01151`, `08775`.)*

---

### 2. `olist_geolocation_dataset.csv`
- **File size:** 61,273,883 bytes (58.44 MB) | **Rows:** 1,000,163 | **Columns:** 5
- **Columns & pandas-inferred types:** `geolocation_zip_code_prefix` (`int64` — raw text is 5 chars; 245,733 rows start with `0`), `geolocation_lat` (`float64`), `geolocation_lng` (`float64`), `geolocation_city` (`object`), `geolocation_state` (`object`)
- **Missing values:** 0 across all columns | **Exact duplicates:** **261,831 (26.18%)**
- **Candidate PK:** **None** in raw form. `geolocation_zip_code_prefix` has only 19,015 unique values (981,148 extra rows). Even (`geolocation_zip_code_prefix`, `geolocation_lat`, `geolocation_lng`) has 720,154 unique combinations (280,009 extra rows).
- **Potential FKs:** Referenced by `customers.customer_zip_code_prefix` and `sellers.seller_zip_code_prefix`.

| # | geolocation_zip_code_prefix | geolocation_lat | geolocation_lng | geolocation_city | geolocation_state |
|---:|---:|---:|---:|---|---|
| 0 | 1037 | -23.545621 | -46.639292 | sao paulo | SP |
| 1 | 1046 | -23.546081 | -46.644820 | sao paulo | SP |
| 2 | 1046 | -23.546129 | -46.642951 | sao paulo | SP |
| 3 | 1041 | -23.544392 | -46.639499 | sao paulo | SP |
| 4 | 1035 | -23.541578 | -46.641607 | sao paulo | SP |

---

### 3. `olist_orders_dataset.csv`
- **File size:** 17,654,914 bytes (16.84 MB) | **Rows:** 99,441 | **Columns:** 8
- **Columns & pandas-inferred types:** `order_id` (`object`), `customer_id` (`object`), `order_status` (`object`), `order_purchase_timestamp` (`object`), `order_approved_at` (`object`), `order_delivered_carrier_date` (`object`), `order_delivered_customer_date` (`object`), `order_estimated_delivery_date` (`object`) — *note: all 5 timestamp columns are read as text (`object`) by default and must be parsed to datetime.*
- **Missing values:** `order_approved_at`: 160 (0.16%); `order_delivered_carrier_date`: 1,783 (1.79%); `order_delivered_customer_date`: 2,965 (2.98%); all others: 0.
- **Exact duplicates:** 0
- **Candidate PK:** `order_id` (99,441 unique, 0 nulls). `customer_id` is also unique (99,441) but serves conceptually as the **FK** to `customers`.
- **Date ranges:**
  - `order_purchase_timestamp`: `2016-09-04 21:15:19` to `2018-10-17 17:30:18`
  - `order_approved_at`: `2016-09-15 12:16:38` to `2018-09-03 17:40:06`
  - `order_delivered_carrier_date`: `2016-10-08 10:34:01` to `2018-09-11 19:48:28`
  - `order_delivered_customer_date`: `2016-10-11 13:46:32` to `2018-10-17 13:22:46`
  - `order_estimated_delivery_date`: `2016-09-30 00:00:00` to `2018-11-12 00:00:00`

| # | order_id | customer_id | order_status | order_purchase_timestamp | order_approved_at | order_delivered_carrier_date | order_delivered_customer_date | order_estimated_delivery_date |
|---:|---|---|---|---|---|---|---|---|
| 0 | `e481f51cbdc54678b7cc49136f2d6af7` | `9ef432eb6251297304e76186b10a928d` | delivered | 2017-10-02 10:56:33 | 2017-10-02 11:07:15 | 2017-10-04 19:55:00 | 2017-10-10 21:25:13 | 2017-10-18 00:00:00 |
| 1 | `53cdb2fc8bc7dce0b6741e2150273451` | `b0830fb4747a6c6d20dea0b8c802d7ef` | delivered | 2018-07-24 20:41:37 | 2018-07-26 03:24:27 | 2018-07-26 14:31:00 | 2018-08-07 15:27:45 | 2018-08-13 00:00:00 |
| 2 | `47770eb9100c2d0c44946d9cf07ec65d` | `41ce2a54c0b03bf3443c3d931a367089` | delivered | 2018-08-08 08:38:49 | 2018-08-08 08:55:23 | 2018-08-08 13:50:00 | 2018-08-17 18:06:29 | 2018-09-04 00:00:00 |
| 3 | `949d5b44dbf5de918fe9c16f97b45f8a` | `f88197465ea7920adcdbec7375364d82` | delivered | 2017-11-18 19:28:06 | 2017-11-18 19:45:59 | 2017-11-22 13:39:59 | 2017-12-02 00:28:42 | 2017-12-15 00:00:00 |
| 4 | `ad21c59c0840e6cb83a9ceb5573f8159` | `8ab97904e6daea8866dbdbc4fb7aad2c` | delivered | 2018-02-13 21:18:39 | 2018-02-13 22:20:29 | 2018-02-14 19:46:34 | 2018-02-16 18:17:02 | 2018-02-26 00:00:00 |

---

### 4. `olist_order_items_dataset.csv`
- **File size:** 15,438,671 bytes (14.72 MB) | **Rows:** 112,650 | **Columns:** 7
- **Columns & pandas-inferred types:** `order_id` (`object`), `order_item_id` (`int64`), `product_id` (`object`), `seller_id` (`object`), `shipping_limit_date` (`object`), `price` (`float64`), `freight_value` (`float64`)
- **Missing values:** 0 across all columns | **Exact duplicates:** 0
- **Candidate PK:** Composite key (`order_id`, `order_item_id`) — 112,650 unique, 0 nulls, 0 duplicates. (`order_id` alone repeats for 9,803 multi-item orders.)
- **Potential FKs:** `order_id` → `orders.order_id`, `product_id` → `products.product_id`, `seller_id` → `sellers.seller_id`.
- **Date range:** `shipping_limit_date`: `2016-09-19 00:15:34` to `2020-04-09 22:35:08` *(note the suspicious 2020 upper date!).*

| # | order_id | order_item_id | product_id | seller_id | shipping_limit_date | price | freight_value |
|---:|---|---:|---|---|---|---:|---:|
| 0 | `00010242fe8c5a6d1ba2dd792cb16214` | 1 | `4244733e06e7ecb4970a6e2683c13e61` | `48436dade18ac8b2bce089ec2a041202` | 2017-09-19 09:45:35 | 58.90 | 13.29 |
| 1 | `00018f77f2f0320c557190d7a144bdd3` | 1 | `e5f2d52b802189ee658865ca93d83a8f` | `dd7ddc04e1b6c2c614352b383efe2d36` | 2017-05-03 11:05:13 | 239.90 | 19.93 |
| 2 | `000229ec398224ef6ca0657da4fc703e` | 1 | `c777355d18b72b67abbeef9df44fd0fd` | `5b51032eddd242adc84c38acab88f23d` | 2018-01-18 14:48:30 | 199.00 | 17.87 |
| 3 | `00024acbcdf0a6daa1e931b038114c75` | 1 | `7634da152a4610f1595efa32f14722fc` | `9d7a1d34a5052409006425275ba1c2b4` | 2018-08-15 10:10:18 | 12.99 | 12.79 |
| 4 | `00042b26cf59d7ce69dfabb4e55b4fd9` | 1 | `ac6c3623068f30de03045865e4e10089` | `df560393f3a51e74553ab94004ba5c87` | 2017-02-13 13:57:51 | 199.90 | 18.14 |

---

### 5. `olist_order_payments_dataset.csv`
- **File size:** 5,777,138 bytes (5.51 MB) | **Rows:** 103,886 | **Columns:** 5
- **Columns & pandas-inferred types:** `order_id` (`object`), `payment_sequential` (`int64`), `payment_type` (`object`), `payment_installments` (`int64`), `payment_value` (`float64`)
- **Missing values:** 0 across all columns | **Exact duplicates:** 0
- **Candidate PK:** Composite key (`order_id`, `payment_sequential`) — 103,886 unique, 0 nulls, 0 duplicates. (`order_id` alone has 4,446 extra rows from split payments/vouchers.)
- **Potential FKs:** `order_id` → `orders.order_id`.

| # | order_id | payment_sequential | payment_type | payment_installments | payment_value |
|---:|---|---:|---|---:|---:|
| 0 | `b81ef226f3fe1789b1e8b2acac839d17` | 1 | credit_card | 8 | 99.33 |
| 1 | `a9810da82917af2d9aefd1278f1dcfa0` | 1 | credit_card | 1 | 24.39 |
| 2 | `25e8ea4e93396b6fa0d3dd708e76c1bd` | 1 | credit_card | 1 | 65.71 |
| 3 | `ba78997921bbcdc1373bb41e913ab953` | 1 | credit_card | 8 | 107.78 |
| 4 | `42fdf880ba16b47b59251dd489d4441a` | 1 | credit_card | 2 | 128.45 |

---

### 6. `olist_order_reviews_dataset.csv`
- **File size:** 14,451,670 bytes (13.78 MB) | **Rows:** 99,224 | **Columns:** 7
- **Columns & pandas-inferred types:** `review_id` (`object`), `order_id` (`object`), `review_score` (`int64`), `review_comment_title` (`object`), `review_comment_message` (`object`), `review_creation_date` (`object`), `review_answer_timestamp` (`object`)
- **Missing values:** `review_comment_title`: 87,656 (88.34%) (+2 whitespace-only); `review_comment_message`: 58,247 (58.70%) (+27 whitespace-only); all others: 0.
- **Exact duplicates:** 0
- **Candidate PK:** Composite key (`review_id`, `order_id`) — 99,224 unique, 0 nulls. Neither `review_id` (98,410 unique; 814 extra rows) nor `order_id` (98,673 unique; 551 extra rows) is unique on its own!
- **Potential FKs:** `order_id` → `orders.order_id`.
- **Date ranges:**
  - `review_creation_date`: `2016-10-02 00:00:00` to `2018-08-31 00:00:00`
  - `review_answer_timestamp`: `2016-10-07 18:32:28` to `2018-10-29 12:27:35`

| # | review_id | order_id | review_score | review_comment_title | review_comment_message | review_creation_date | review_answer_timestamp |
|---:|---|---|---:|---|---|---|---|
| 0 | `7bc2406110b926393aa56f80a40eba40` | `73fc7af87114b39712e6da79b0a377eb` | 4 | NaN | NaN | 2018-01-18 00:00:00 | 2018-01-18 21:46:59 |
| 1 | `80e641a11e56f04c1ad469d5645fdfde` | `a548910a1c6147796b98fdf73dbeba33` | 5 | NaN | NaN | 2018-03-10 00:00:00 | 2018-03-11 03:05:13 |
| 2 | `228ce5500dc1d8e020d8d1322874b6f0` | `f9e4b658b201a9f2ecdecbb34bed034b` | 5 | NaN | NaN | 2018-02-17 00:00:00 | 2018-02-18 14:36:24 |
| 3 | `e64fb393e7b32834bb789ff8bb30750e` | `658677c97b385a9be170737859d3511b` | 5 | NaN | Recebi bem antes do prazo estipulado. | 2017-04-21 00:00:00 | 2017-04-21 22:02:06 |
| 4 | `f7c4243c7fe1938f181bec41a392bdeb` | `8e6bfb81e283fa7e4f11123a3fb894f1` | 5 | NaN | Parabéns lojas lannister adorei comprar pela Internet seguro e prático Parabéns a todos feliz Páscoa | 2018-03-01 00:00:00 | 2018-03-02 10:26:53 |

---

### 7. `olist_products_dataset.csv`
- **File size:** 2,379,446 bytes (2.27 MB) | **Rows:** 32,951 | **Columns:** 9
- **Columns & pandas-inferred types:** `product_id` (`object`), `product_category_name` (`object`), `product_name_lenght` (`float64` — **typo in raw header**), `product_description_lenght` (`float64` — **typo in raw header**), `product_photos_qty` (`float64`), `product_weight_g` (`float64`), `product_length_cm` (`float64`), `product_height_cm` (`float64`), `product_width_cm` (`float64`). *(The numeric count columns became `float64` only because of missing values; conceptually they are integers.)*
- **Missing values:** `product_category_name`, `product_name_lenght`, `product_description_lenght`, `product_photos_qty`: **610 (1.85%)** each; `product_weight_g`, `product_length_cm`, `product_height_cm`, `product_width_cm`: **2 (0.01%)** each; `product_id`: 0.
- **Exact duplicates:** 0
- **Candidate PK:** `product_id` (32,951 unique, 0 nulls).
- **Potential FKs:** `product_category_name` → `product_category_name_translation.product_category_name`.

| # | product_id | product_category_name | product_name_lenght | product_description_lenght | product_photos_qty | product_weight_g | product_length_cm | product_height_cm | product_width_cm |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | `1e9e8ef04dbcff4541ed26657ea517e5` | perfumaria | 40.0 | 287.0 | 1.0 | 225.0 | 16.0 | 10.0 | 14.0 |
| 1 | `3aa071139cb16b67ca9e5dea641aaa2f` | artes | 44.0 | 276.0 | 1.0 | 1000.0 | 30.0 | 18.0 | 20.0 |
| 2 | `96bd76ec8810374ed1b65e291975717f` | esporte_lazer | 46.0 | 250.0 | 1.0 | 154.0 | 18.0 | 9.0 | 15.0 |
| 3 | `cef67bcfe19066a932b7673e239eb23d` | bebes | 27.0 | 261.0 | 1.0 | 371.0 | 26.0 | 4.0 | 26.0 |
| 4 | `9dc1a7de274444849c219cff195d0b71` | utilidades_domesticas | 37.0 | 402.0 | 4.0 | 625.0 | 20.0 | 17.0 | 13.0 |

---

### 8. `olist_sellers_dataset.csv`
- **File size:** 174,703 bytes (0.17 MB) | **Rows:** 3,095 | **Columns:** 4
- **Columns & pandas-inferred types:** `seller_id` (`object`), `seller_zip_code_prefix` (`int64` — raw text is 5 chars; 1,027 rows start with `0`), `seller_city` (`object`), `seller_state` (`object`)
- **Missing values:** 0 across all columns | **Exact duplicates:** 0
- **Candidate PK:** `seller_id` (3,095 unique, 0 nulls).
- **Potential FKs:** `seller_zip_code_prefix` → `geolocation.geolocation_zip_code_prefix` (not unique in geolocation).

| # | seller_id | seller_zip_code_prefix | seller_city | seller_state |
|---:|---|---:|---|---|
| 0 | `3442f8959a84dea7ee197c632cb2df15` | 13023 | campinas | SP |
| 1 | `d1b65fc7debc3361ea86b5f14c68d2e2` | 13844 | mogi guacu | SP |
| 2 | `ce3ad9de960102d0677a81f5d0bb7b2d` | 20031 | rio de janeiro | RJ |
| 3 | `c0f3eea2e14555b6faeea3dd58c1b1c3` | 4195 | sao paulo | SP |
| 4 | `51a04a8a6bdcb23deccc82b0b80742cf` | 12914 | braganca paulista | SP |

---

### 9. `product_category_name_translation.csv`
- **File size:** 2,613 bytes (<0.01 MB) | **Rows:** 71 | **Columns:** 2
- **Columns & pandas-inferred types:** `product_category_name` (`object`), `product_category_name_english` (`object`)
- **Missing values:** 0 across all columns | **Exact duplicates:** 0
- **Candidate PK:** `product_category_name` (71 unique; `product_category_name_english` is also 71 unique).
- **UTF-8 BOM:** **Yes** (`\xef\xbb\xbf`).

| # | product_category_name | product_category_name_english |
|---:|---|---|
| 0 | beleza_saude | health_beauty |
| 1 | informatica_acessorios | computers_accessories |
| 2 | automotivo | auto |
| 3 | cama_mesa_banho | bed_bath_table |
| 4 | moveis_decoracao | furniture_decor |
