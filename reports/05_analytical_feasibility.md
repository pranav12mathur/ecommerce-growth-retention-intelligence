# 05 — Analytical Feasibility Assessment

> **Important Distinction:** This report evaluates what the **available columns** *can* and *cannot* legitimately answer. It does **not** present final analytical findings or conclusions — only **feasibility** based on verified schema, coverage, and data quality.

---

## Classification Legend

- **Fully answerable:** All required columns exist with reliable coverage and sound definitions.
- **Partially answerable:** Useful insights can be generated, **but** key data limitations, proxies, or missing columns require explicit caveats.
- **Not answerable:** Core required data simply does not exist in the 9 CSV files; attempting it would require fabrication or unsupported guessing.

---

## Feasibility Matrix (All 12 Business Questions)

| # | Business Question | Classification | Available Columns / Evidence | Key Limitations / Why Caveated |
|---|---|---|---|---|
| 1 | **Customer retention** | **Partially answerable** | `customer_unique_id`, `order_purchase_timestamp`, `order_status` (20 full months: 2017-01 to 2018-08) | Only **3.00%** delivered repeat rate; **922/3,120** repeat gaps are `<24h`; **no marketing/acquisition channel**, **no account creation/churn event**; cohorts near `2018-08` are **right-censored** *(not enough time has passed to observe repeat orders!)*. |
| 2 | **Repeat purchasing** | **Fully answerable** *(with caveat)* | `customer_unique_id`, `order_id`, `order_purchase_timestamp`, `price`, `freight_value`, `product_category_name` | Must use `customer_unique_id` (not `customer_id`). Report sensitivity check separating `<24h` split orders from true multi-day repeats. Note: small repeat sample (2,801 buyers). |
| 3 | **Customer segmentation** | **Partially answerable** | **RFM** *(Recency, Frequency, Monetary)* using `customer_unique_id`, `order_purchase_timestamp`, `price`/`payment_value`; geography (`customer_state`/`city`); category preference; payment method | No **demographics** (age, gender, income), no **browsing/engagement** behavior, and Frequency is **heavily skewed** (96.9%+ of buyers have `F = 1`, so classic 1–5 Frequency quintiles collapse without custom buckets like `1` vs `2+`!). |
| 4 | **Revenue concentration** | **Fully answerable** | `order_items.price`, `freight_value`, `order_payments.payment_value`, `product_id`, `product_category_name`, `seller_id`, `customer_unique_id`, `customer_state` | Must define metric clearly (**GMV = `price`**, vs. **Gross Checkout = `price + freight`**, vs. **Collected Payment = `payment_value`**), choose order status (`delivered`), and avoid join multiplication. |
| 5 | **Delivery performance** | **Fully answerable** | `order_purchase_timestamp`, `order_approved_at`, `order_delivered_carrier_date`, `order_delivered_customer_date`, `order_estimated_delivery_date`, `shipping_limit_date`, `customer_state`, `seller_state` | Exclude/flag the **8 delivered orders** missing delivery date, **23 orders** with `delivered < carrier`, **166** `carrier < purchase`, **1,359** `carrier < approved`, and `shipping_limit_date` outliers (2020). Straight-line distance is possible after cleaning `geolocation` (not true road distance). |
| 6 | **Customer satisfaction** | **Partially answerable** | `review_score` (1–5), `review_comment_title`/`message`, `review_creation_date`, `review_answer_timestamp` | **768 orders** have no review; **8,320 reviews** were created *before* delivery; **58.70%** lack comment text (and existing text is in **Portuguese**); no return/refund reason column or customer-support ticket data. |
| 7 | **Seller performance** | **Partially answerable** | `seller_id`, `price`, `freight_value`, `shipping_limit_date`, `order_delivered_carrier_date`, `review_score`, `order_status` | Can measure seller GMV, late dispatch rate (`carrier > shipping_limit`), cancellations, and avg review score — **but** multi-seller orders (1,278 orders) share one order-level review score, and we have **no seller tenure, inventory/stockout, or commission** data. |
| 8 | **Geographic analysis** | **Fully answerable** *(State/City)* / **Partially** *(Zip/Map)* | `customer_state` (27), `customer_city` (4,119), `seller_state` (23), `seller_city` (611), `geolocation` zip/lat/lng | State-level analysis is very clean (100% populated). City-level seller names need cleaning (18 messy strings). Zip-level maps require deduplicating `geolocation`, removing **31 out-of-Brazil coords**, fixing **8 multi-state zips**, and accepting **278 unmatched customer rows** / **7 sellers**. |
| 9 | **Discount effectiveness** | **Not answerable** | Only `price`, `freight_value`, `payment_type == 'voucher'` | **No list price / MSRP**, **no discount amount or %**, **no coupon/promo code**, and **no A/B test or campaign flags**. `voucher` only tells us *how* the customer paid, not *whether* a discount drove the purchase (vouchers can be store credit/refunds/gift cards!). |
| 10 | **Profitability** | **Not answerable** | Only top-line `price`, `freight_value`, `payment_value` | **No Cost of Goods Sold (COGS)**, **no marketplace commission/take rate**, **no actual shipping carrier cost** (vs. charged freight), **no payment gateway fee**, **no ad spend/CAC**, **no taxes or refund costs**. Calling GMV "profit" is a classic interview red flag! |
| 11 | **Purchase funnel analysis** | **Not answerable** *(for true conversion)* | Only post-checkout `order_status` milestones (`created` → `approved` → `invoiced` → `processing` → `shipped` → `delivered`) | **No website sessions, impressions, product views, add-to-cart, or checkout abandonment logs.** You can analyze the **post-order fulfillment pipeline**, NOT the marketing/website purchase funnel. |
| 12 | **Customer lifetime value (CLV / LTV)** | **Partially answerable** *(Historical Spend only)* | Historical cumulative revenue per `customer_unique_id` (`SUM(price)` / `SUM(payment_value)`) | **Predictive / true profit-based LTV is NOT reliably answerable**: (a) **no gross margin/COGS**, (b) **no CAC**, (c) **97% of customers buy only once**, leaving very weak repeat-purchase signal for probabilistic LTV models, and (d) only ~20 full months of history. |

---

## Summary Count

| Classification | Count | Topics |
|---|---:|---|
| **Fully answerable** | **4** | Repeat purchasing *(with `<24h` caveat)*, Revenue concentration, Delivery performance, Geographic analysis *(state level)* |
| **Partially answerable** | **5** | Customer retention, Customer segmentation (RFM), Customer satisfaction, Seller performance, Historical customer spend (CLV proxy) |
| **Not answerable** | **3** | Discount effectiveness, Profitability, Website purchase funnel |

---

## Interview Positioning Tip (Why Honesty Beats Overpromising)

Saying *"we cannot calculate profitability or website conversion funnel because COGS, ad spend, and clickstream data are missing from this dataset"* will **impress** interviewers at IBM, Deloitte, Infosys, and Accenture far more than inventing fake margins or calling `price` "profit." It proves **analytical integrity** and **commercial awareness**.

Similarly, distinguishing:
- **GMV** *(Gross Merchandise Value = `SUM(order_items.price)`)* vs.
- **Total Order Value** *(`SUM(price + freight_value)`)* vs.
- **Collected Payment** *(`SUM(order_payments.payment_value)`)*  
immediately elevates your project above typical beginner portfolios.
