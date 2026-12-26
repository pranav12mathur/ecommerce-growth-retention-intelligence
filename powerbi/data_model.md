# Power BI — Star-Schema Data Model Documentation

> **Model File:** [`E-Commerce_Growth_Intelligence.SemanticModel/definition/`](E-Commerce_Growth_Intelligence.SemanticModel/definition/)  
> **Compatibility Level:** `1600` (TMDL, Power BI Desktop `2.161.851.0`)  
> **Mode:** **Import** · **Tables:** **12** (5 dims + 4 facts + 2 summary views + `_Measures`) · **Relationships:** **8** (7 Active, 1 Inactive)

## Visual Model Diagram

```mermaid
erDiagram
    dim_date ||--o{ fact_orders : "date_key -> purchase_date_key (1:*, Single, Active)"
    dim_customer ||--o{ fact_orders : "customer_id (1:*, Single, Active)"
    fact_orders ||--o{ fact_order_items : "order_id (1:*, Single, Active)"
    fact_orders ||--o{ fact_payments : "order_id (1:*, Single, Active)"
    fact_orders ||--o{ fact_reviews : "order_id (1:*, Single, Active)"
    dim_product ||--o{ fact_order_items : "product_id (1:*, Single, Active)"
    dim_seller ||--o{ fact_order_items : "seller_id (1:*, Single, Active)"
    dim_geography }o..o{ dim_customer : "zip_code_prefix (1:*, INACTIVE)"
```

## Table Grains & Role

| Table | Source Object | Grain | Expected Rows | Role |
|---|---|---|---:|---|
| `_Measures` | Blank M table | N/A | 0 | Container for 62 DAX measures (6 Display Folders) |
| `dim_date` | `warehouse.dim_date` | 1 calendar date (`2016-09-01`–`2018-12-31`) | 852 | Date Dimension (`dataCategory: Time`) |
| `dim_customer` | `warehouse.dim_customer` | 1 order-scoped `customer_id` | 99,441 | Dimension (carries persistent `customer_unique_id`) |
| `dim_product` | `warehouse.dim_product` | 1 product SKU | 32,951 | Dimension |
| `dim_seller` | `warehouse.dim_seller` | 1 marketplace seller | 3,095 | Dimension |
| `dim_geography` | `warehouse.dim_geography` | 1 valid 5-char ZIP centroid | 19,011 | Reference Lookup (inactive link to `dim_customer`) |
| `fact_orders` | `warehouse.fact_orders` | 1 customer order | 99,441 | Core header fact + SLA calculated columns |
| `fact_order_items` | `warehouse.fact_order_items` | 1 line item inside an order | 112,650 | Merchandise & freight fact |
| `fact_payments` | `warehouse.fact_payments` | 1 payment transaction | 103,886 | Payment fact |
| `fact_reviews` | `warehouse.fact_reviews` | 1 review–order link | 99,224 | Review score fact (no heavy text blobs) |
| `vw_customer_metrics` | `analytics.vw_customer_metrics` | 1 `customer_unique_id` | 96,096 | Standalone summary table (retention & `<24h` check) |
| `vw_customer_retention` | `analytics.vw_customer_retention` | 1 `(cohort_month, month_number)` | ~210 | Standalone summary table (cohort heatmap) |

## Modeling Rules Enforced
- **Zero fact-to-fact many-to-many relationships.**
- **Zero permanent bidirectional relationships.** (`Unique Customers` uses scoped `CROSSFILTER(..., Both)` strictly inside that single measure.)
- **Zero ambiguous filter paths:** `dim_geography → dim_customer` is explicitly `isActive: false`.
- **Technical keys hidden** (`date_key`, `customer_id`, `product_id`, `order_id`, `order_item_id`, `payment_sequential`, `review_id`, `delay_bucket_sort`, `Placeholder`).
- **No double-counting:** `fact_order_items`, `fact_payments`, and `fact_reviews` all sit cleanly downstream of `fact_orders`, never joined directly to one another.
- **Filter-Responsiveness Matrix (Important!):**
  - **Responds to `dim_date` & `dim_customer` slicers:** `Delivered Orders`, `Merchandise Revenue`, `Freight Revenue`, `GMV`, `Unique Customers` (core), `Merchandise AOV`, `Late Delivery Rate`, `Average Review Score`, `Low Review Rate`, `Active Sellers`.
  - **Intentionally non-responsive to `dim_date` slicers:** Standalone `vw_customer_metrics` measures (`Unique Customers (All History)` = `93,358`, `One-Time Customers`, `Repeat Customers` = `2,801`, `Repeat Customer Rate` = `3.00%`, `Multi-Day Repeat Customer Rate` = `2.13%`) and Page 7 core audit cards (`REMOVEFILTERS(dim_date)` + `is_core_window = TRUE`).
- **Report-level Core Window Filter:** `report.json` applies `dim_date[is_core_window] = TRUE` (`2017-01-01`–`2018-08-31`) consistently across all report visuals (users can toggle it inside the Filters pane).
- **`actual_delivery_days` precision:** Upgraded to `DATEDIFF(..., SECOND) / 86400.0` to match PostgreSQL `EXTRACT(EPOCH)/86400.0` exactly.
- **Unmatched keys handled safely:** `dim_customer` retains all `99,441` rows including `279` ZIPs absent from `dim_geography` (`has_geo_match = FALSE`); `fact_orders` retains the `1` delivered order missing payment.
