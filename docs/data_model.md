# Data Model & Join Strategy

## Warehouse Layers (`ecommerce_analytics`)
- **`staging`**: 9 typed 1:1 landing tables loaded from cleaned CSVs via PostgreSQL `COPY`.
- **`warehouse`**: Star-schema-oriented dimensions and fact tables.
- **`analytics`**: 9 reusable, pre-aggregated views designed for safe querying.

## Dimensions (`warehouse`)
- `dim_geography` (`19,011` rows, PK: `zip_code_prefix CHAR(5)`) — 1 valid centroid per ZIP prefix.
- `dim_customer` (`99,441` rows, PK: `customer_id`) — order-scoped ID; carries persistent **`customer_unique_id`**.
- `dim_product` (`32,951` rows, PK: `product_id`) — category names + authentic English translations (`NULL` for 2 untranslated slugs; `'unknown'` for 610 missing).
- `dim_seller` (`3,095` rows, PK: `seller_id`) — cleaned & raw city, state, ZIP.
- `dim_date` (`852` rows, PK: `date_key`) — continuous calendar `2016-09-01` to `2018-12-31`, `is_core_window` flag.

## Fact Tables (`warehouse`)
- `fact_orders` (`99,441` rows, PK: `order_id`) — 1 row per order.
- `fact_order_items` (`112,650` rows, PK: `order_id, order_item_id`) — 1 row per line item.
- `fact_payments` (`103,886` rows, PK: `order_id, payment_sequential`) — 1 row per payment transaction.
- `fact_reviews` (`99,224` rows, PK: `review_id, order_id`) — 1 row per review–order link.

## Preventing Join Multiplication
`order_items`, `order_payments`, and `order_reviews` are independent `1:N` children of `fact_orders`. Joining them directly inflates item revenue by **`+R$ 617,471.64` (+4.54%)** and payment value by **`+R$ 4,299,262.59` (+26.86%)**. In SQL, `analytics.vw_order_summary` pre-aggregates each child independently to `order_id` before `LEFT JOIN`ing. In Power BI, all relationships flow **single-direction (`1:*`)** from dimensions into facts, and `dim_geography → dim_customer` is explicitly **inactive**.

For full Power BI relationship details, see [`../powerbi/data_model.md`](../powerbi/data_model.md).
