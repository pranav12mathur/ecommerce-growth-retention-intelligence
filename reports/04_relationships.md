# 04 — Relational Structure & Join Safety Guide

> **Why this matters in interviews:** Most beginner portfolio projects blindly `JOIN` all Olist tables together and accidentally **double-count millions of Reais in revenue**. Showing *why* you aggregate before joining proves genuine SQL & data modeling maturity.

---

## 1. Visual Schema Diagram

```mermaid
erDiagram
    CUSTOMERS ||--|| ORDERS : "customer_id (1:1)"
    ORDERS ||--o{ ORDER_ITEMS : "order_id (1:N, 775 have 0)"
    ORDERS ||--o{ ORDER_PAYMENTS : "order_id (1:N, 1 has 0)"
    ORDERS ||--o{ ORDER_REVIEWS : "order_id (1:N, 768 have 0)"
    PRODUCTS ||--o{ ORDER_ITEMS : "product_id (1:N)"
    SELLERS ||--o{ ORDER_ITEMS : "seller_id (1:N)"
    PRODUCT_CATEGORY_TRANSLATION ||--o{ PRODUCTS : "product_category_name (1:N, 2 missing)"
    GEOLOCATION }o..o{ CUSTOMERS : "zip_code_prefix (M:N! AGGREGATE FIRST)"
    GEOLOCATION }o..o{ SELLERS : "zip_code_prefix (M:N! AGGREGATE FIRST)"
```

*(Dashed lines show unsafe many-to-many reference joins that must NEVER be run directly against raw `geolocation`.)*

---

## 2. Table Grains & Key Summary

| Table | One Row Represents (Grain) | Primary Key | Foreign Keys |
|---|---|---|---|
| `customers` | One order-specific customer record | `customer_id` | `customer_zip_code_prefix` → `geolocation` (ref only) |
| `orders` | One order | `order_id` | `customer_id` → `customers` |
| `order_items` | One line item within an order | (`order_id`, `order_item_id`) | `order_id`, `product_id`, `seller_id` |
| `order_payments` | One payment transaction on an order | (`order_id`, `payment_sequential`) | `order_id` |
| `order_reviews` | One review–order link | (`review_id`, `order_id`) | `order_id` |
| `products` | One product SKU | `product_id` | `product_category_name` → `translation` |
| `sellers` | One marketplace seller | `seller_id` | `seller_zip_code_prefix` → `geolocation` (ref only) |
| `product_category_name_translation` | One Portuguese → English category mapping | `product_category_name` | — |
| `geolocation` | One coordinate sample for a zip prefix | *None (needs aggregation to zip)* | Referenced by `customers` & `sellers` |

---

## 3. Verified Foreign-Key Relationships & Cardinality

*(Cardinality tells you how many rows on the left match how many rows on the right: `1:1` = one-to-one, `1:N` = one-to-many, `M:N` = many-to-many.)*

| Join Path | Relationship Type | Distinct Left | Distinct Right | Left Unmatched | Right Unmatched | Safe to Join Directly? |
|---|---|---:|---:|---:|---:|---|
| `orders.customer_id` → `customers.customer_id` | **1:1** | 99,441 | 99,441 | 0 | 0 | **Yes** |
| `order_items.order_id` → `orders.order_id` | **N:1** (optional on `orders`) | 98,666 | 99,441 | 0 | **775** | **Yes** (use `LEFT JOIN` from `orders` to keep canceled/unavailable orders) |
| `order_items.product_id` → `products.product_id` | **N:1** | 32,951 | 32,951 | 0 | 0 | **Yes** |
| `order_items.seller_id` → `sellers.seller_id` | **N:1** | 3,095 | 3,095 | 0 | 0 | **Yes** |
| `order_payments.order_id` → `orders.order_id` | **N:1** (optional on `orders`) | 99,440 | 99,441 | 0 | **1** | **Yes** (if NOT combined with `order_items` or `order_reviews`!) |
| `order_reviews.order_id` → `orders.order_id` | **N:1** (optional on `orders`) | 98,673 | 99,441 | 0 | **768** | **Yes** (if NOT combined with `order_items` or `order_payments`!) |
| `products.product_category_name` → `translation` | **N:1** (610 nulls) | 73 | 71 | **2** | 0 | **Yes** (use `LEFT JOIN` so you don't lose 610 null + 13 untranslated products) |
| `customers.zip` → `geolocation.zip` | **M:N** | 14,994 | 19,015 | **157** (278 rows) | 4,178 | **NO — aggregate `geolocation` to 1 row/zip first!** |
| `sellers.zip` → `geolocation.zip` | **M:N** | 2,246 | 19,015 | **7** (7 rows) | 16,776 | **NO — aggregate `geolocation` to 1 row/zip first!** |

**Why are 775 orders missing from `order_items`?**  
Checked by `order_status`: `unavailable` (603), `canceled` (164), `created` (5), `invoiced` (2), `shipped` (1). **0** `delivered` orders are missing items!  
**Why is 1 order missing from `order_payments`?**  
That single order (`bfbd0f9bdef84302105ad712db648a6c`, `2016-09-15`) has `order_status = 'delivered'`.  
**Why are 768 orders missing from `order_reviews`?**  
Includes 646 `delivered` orders, 75 `shipped`, 20 `canceled`, 14 `unavailable`, 6 `processing`, 5 `invoiced`, 2 `created`. Not every buyer leaves a review.

---

## 4. Measured Proof of Row Multiplication & Double Counting

**What is row multiplication?**  
When an order has **2 items** AND **2 payments**, joining `order_items` to `order_payments` on `order_id` matches *every item with every payment*, creating **2 × 2 = 4 rows**! Both `SUM(price)` and `SUM(payment_value)` get inflated!

Here is what actually happened when we tested naive joins in Python on this dataset:

| Join Step | Row Count | `SUM(price)` (R$) | Error vs True Item GMV | `SUM(payment_value)` (R$) | Error vs True Payments |
|---|---:|---:|---:|---:|---:|
| True baselines (`order_items` / `order_payments` alone) | 112,650 / 103,886 | **13,591,643.70** | Baseline | **16,008,872.12** | Baseline |
| `orders` alone | 99,441 | — | — | — | — |
| `orders INNER JOIN order_items` | 112,650 | 13,591,643.70 | R$ 0.00 | — | — |
| + `INNER JOIN order_payments` *(UNSAFE!)* | **117,601** | **14,209,115.34** | **+R$ 617,471.64 (+4.54%)** | **20,308,134.71** | **+R$ 4,299,262.59 (+26.86%)** |
| + `INNER JOIN order_reviews` *(UNSAFE!)* | **117,329** | **14,141,001.32** | **+R$ 549,357.62** *(also silently drops unreviewed orders!)* | *(further distorted)* | *(both multiplied & dropped!)* |
| `customers INNER JOIN raw geolocation` *(UNSAFE!)* | **15,083,455** | — | — | — | **151.7× row explosion!** |

*(Additional warning: using `INNER JOIN` instead of `LEFT JOIN` to `order_reviews` silently drops 768 orders with no reviews — skewing revenue and order counts!)*

### Safe Join Pattern (For Future SQL / Power BI Phase)
1. **Build fact tables at their natural grain** — keep an `orders`-level summary table separate from an `order_items`-level table.
2. **Pre-aggregate child tables to 1 row per `order_id` before joining to `orders`:**
   - Summarize `order_payments` per `order_id` (e.g., `total_payment_value`, `payment_count`, `primary_payment_type`).
   - Summarize `order_reviews` per `order_id` (e.g., `avg_review_score` or latest `review_score`, `review_count`).
   - Summarize `order_items` per `order_id` (e.g., `item_count`, `total_item_price`, `total_freight_value`, `distinct_sellers`).
3. **Pre-aggregate `geolocation` to 1 row per `geolocation_zip_code_prefix`** (using median lat/lng after filtering out invalid out-of-Brazil coordinates) before joining to `customers` or `sellers`.

---

## 5. Which Customer Identifier Should Be Used for Repeat Purchase Analysis?

| Identifier | Unique Values | Max Orders per ID | Repeat Buyers (All Statuses) | Repeat Buyers (Delivered Only) | Verdict |
|---|---:|---:|---:|---:|---|
| `customer_id` | 99,441 | **1** | **0 (0.00%)** | **0 (0.00%)** | **WRONG** — Olist generates a new `customer_id` for *every* order. |
| `customer_unique_id` | 96,096 (93,358 deliv.) | **17** | **2,997 (3.12%)** | **2,801 (3.00%)** | **CORRECT** — Tracks the actual person across orders. |

**Order count distribution per `customer_unique_id` (all statuses):**
- 1 order: **93,099** (96.88%)
- 2 orders: **2,745** (2.86%)
- 3 orders: **203** (0.21%)
- 4 orders: **30** | 5 orders: **8** | 6 orders: **6** | 7 orders: **3** | 9 orders: **1** | 17 orders: **1**

> **Senior-Analyst Caveat:** Even with `customer_unique_id`, **922 of 3,120** consecutive delivered order gaps (29.55%) are `< 24 hours`. When we analyze retention later, we should report both:
> 1. Raw `customer_unique_id` repeat rate (`3.00%` delivered), **and**
> 2. Multi-day repeat rate (orders placed `> 24h` or `> 7 days` apart) as a sensitivity check!
