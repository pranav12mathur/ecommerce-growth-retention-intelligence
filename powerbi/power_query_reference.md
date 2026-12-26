# Power BI — Power Query (M) Reference

> **Connection Mode:** **Import** (recommended for performance and portability)  
> **Driver:** Built-in Power BI Desktop `Npgsql` PostgreSQL connector (`PostgreSQL.Database`)  
> **Credentials:** **Zero passwords stored in PBIP/TMDL.** Power BI Desktop prompts once for your local PostgreSQL username/password and encrypts it in Windows Credential Store.

## Parameters (`expressions.tmdl`)

| Parameter | Default Value | Purpose |
|---|---|---|
| `PgServer` | `"localhost:5432"` | Host and port of PostgreSQL 18.6 |
| `PgDatabase` | `"ecommerce_analytics"` | Target analytics database |

## Query Folding & Optimization Choices

1. **No raw staging tables loaded:** Only modeled `warehouse.*` tables and 2 compact `analytics.*` summary views are imported.
2. **Skipped 1M-row raw `geolocation`:** Imports pre-aggregated `warehouse.dim_geography` (`19,011` rows) instead of `1,000,163` raw rows (~98% size reduction!).
3. **Excluded heavy free-text & unused columns via `Table.SelectColumns` (folds to SQL `SELECT`!):**
   - `fact_reviews`: dropped `review_comment_title` and `review_comment_message` (Portuguese free text, 58.7%–88.3% blank).
   - `dim_product`: kept core category, weight, and flag columns only.
   - `dim_seller`: dropped `seller_city_raw`.
   - `fact_payments`: dropped `is_invalid_installments`.
4. **Placeholder `_Measures` table:** Empty typed M table (`#table(type table [Placeholder = Int64.Type], {})`) holding all 51 DAX measures cleanly.

## Standard M Pattern Used Across Tables

```powerquery
let
    Source = PostgreSQL.Database(PgServer, PgDatabase),
    Tbl = Source{[Schema="warehouse",Item="fact_order_items"]}[Data]
in
    Tbl
```

For column-pruned tables (e.g., `fact_reviews`):

```powerquery
let
    Source = PostgreSQL.Database(PgServer, PgDatabase),
    Tbl = Source{[Schema="warehouse",Item="fact_reviews"]}[Data],
    SelectedCols = Table.SelectColumns(Tbl, {
        "review_id", "order_id", "review_score", "review_creation_date",
        "has_comment_message", "is_shared_review_id", "is_multi_review_order",
        "is_review_before_delivery"
    })
in
    SelectedCols
```
