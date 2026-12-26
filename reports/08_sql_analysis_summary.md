# 08 — SQL Business Analysis Summary

> **Source:** Executed directly in **PostgreSQL 18.6** (`ecommerce_analytics`) via [`sql/06_business_analysis.sql`](../sql/06_business_analysis.sql)  
> **Primary Reporting Population:** `order_status = 'delivered'` inside the 20 complete operating months **2017-01 through 2018-08** (`is_core_window = TRUE`), unless explicitly noted as All History.  
> **Validation Status:** **30 / 30 SQL validation checks PASSED** (0 failures; exact financial reconciliation across `staging`, `warehouse`, and `analytics.vw_order_summary`).

---

## 1. Executive KPI Baseline (Q01)

| Scope | Delivered Orders | Unique Customers | Items Sold | Merchandise Revenue (`price`) | Freight Revenue | GMV (`price + freight`) | Payment Value | AOV (Merchandise) | AOV (GMV) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Core Window (2017-01 to 2018-08)** | **96,211** | **93,104** | **109,880** | **`R$ 13,181,027.13`** | **`R$ 2,192,092.88`** | **`R$ 15,373,120.01`** | **`R$ 15,375,875.44`** | **`R$ 137.00`** | **`R$ 159.79`** |
| All History (2016-09 to 2018-10) | 96,478 | 93,358 | 110,197 | `R$ 13,221,498.11` | `R$ 2,198,275.64` | `R$ 15,419,773.75` | `R$ 15,422,461.77` | `R$ 137.04` | `R$ 159.83` |

*(Non-core delivered orders total only 267: `2016-09`: 1, `2016-10`: 265, `2016-12`: 1. Months `2016-11`, `2018-09`, and `2018-10` have **0** delivered orders. Remember: **Payment value is NOT profit**.)*

---

## 2. Revenue & Growth Trends (Q02–Q05)

- **Peak Month:** **November 2017** (Black Friday period) ranked **#1** in both orders (**7,289**) and merchandise revenue (**`R$ 987,765.37`**, `+52.37%` MoM revenue / `+62.77%` MoM orders), followed by December 2017 pullback (`-26.50%` MoM to `R$ 726,033.19`).
- **2018 Plateau:** After rapid 2017 ramp-up, monthly revenue stabilized between **`R$ 826,437.13`** (`2018-02`) and **`R$ 977,544.69`** (`2018-05`, rank #2).
- **YoY Growth (Jan–Aug 2018 vs. Jan–Aug 2017):** Still strongly positive, but decelerating as the base grew:
  - Jan: **`+727.06%`** (`R$ 111.8k` → `R$ 924.6k`) | Apr: **`+185.77%`** | May: **`+99.77%`** | Jul: **`+80.22%`** | Aug: **`+51.18%`** (`R$ 554.7k` → `R$ 838.6k`).
- **Day-of-Week Seasonality (Q05):** Weekdays outperform weekends — **Monday** is peak (`15,660` orders, **16.28%** share, `R$ 2,165,304.06`), **Tuesday** #2 (`16.06%`), while **Saturday** is lowest (`10,519` orders, **10.93%**). **Friday** has the highest AOV (`R$ 139.56`); **Sunday** has the lowest (`R$ 132.87`).

*(Data-quality note caught during execution: `2017-01` originally showed `+1,025,573.03%` MoM growth when `LAG()` compared against `2016-12`'s single `R$ 10.90` delivered order. `analytics.vw_monthly_performance` was updated to return `NULL` MoM growth on transitions entering the core window.)*

### Key Monthly Snapshot (Selected Months from Q02)

| Month | Delivered Orders | Unique Customers | Merchandise Revenue | AOV (Merch.) | MoM Rev. Growth | Rev. Rank |
|---|---:|---:|---:|---:|---:|---:|
| `2017-01` | 750 | 718 | `R$ 111,798.36` | `R$ 149.06` | — *(core start)* | 20 |
| `2017-05` | 3,546 | 3,479 | `R$ 489,338.25` | `R$ 138.00` | `+43.64%` | 14 |
| `2017-10` | 4,478 | 4,417 | `R$ 648,247.65` | `R$ 144.76` | `+6.73%` | 11 |
| **`2017-11`** | **7,289** | **7,183** | **`R$ 987,765.37`** | `R$ 135.51` | **`+52.37%`** | **1** |
| `2017-12` | 5,513 | 5,450 | `R$ 726,033.19` | `R$ 131.69` | `-26.50%` | 10 |
| `2018-01` | 7,069 | 6,974 | `R$ 924,645.00` | `R$ 130.80` | `+27.36%` | 5 |
| `2018-03` | 7,003 | 6,914 | `R$ 953,356.25` | `R$ 136.14` | `+15.36%` | 4 |
| `2018-05` | 6,749 | 6,693 | `R$ 977,544.69` | `R$ 144.84` | `+0.41%` | 2 |
| `2018-08` | 6,351 | 6,310 | `R$ 838,576.64` | `R$ 132.04` | `-3.38%` | 8 |

---

## 3. Customer Intelligence & Retention (Q06–Q10)

### Raw vs. Multi-Day Repeat Purchase Rate (All Delivered History — Q06)
| Metric | Value |
|---|---:|
| Unique delivered customers (`customer_unique_id`) | **93,358** |
| One-time customers (`1` order) | **90,557 (97.00%)** — `R$ 12,493,089.36` (**94.49%** of revenue) |
| **Raw repeat customers (`>=2` delivered orders)** | **2,801 (3.00%)** |
| **True multi-day repeat customers (`>=24h` gap)** | **1,991 (2.13%)** |
| Sub-24h-only repeat customers *(likely split checkouts)* | **810 (0.87%)** — **28.9%** of all repeat buyers! |

### Monthly Cohort Retention (Q09, Cohorts `2017-01` to `2018-02`)
- Across every observable cohort, **Month 1 retention ranges from just `0.18%` (`2017-02`) to `0.72%` (`2017-10`)**.
- **Months 2–6** stay below **`0.55%`** in every single cohort (`0.09%`–`0.55%`).
- **Business takeaway:** Olist's marketplace operates predominantly as a **transactional acquisition engine**, not a habitual repeat-purchase platform — making retention initiatives a huge strategic opportunity (and making probabilistic LTV modeling unreliable on this data).

### Frequency-Aware Customer Segmentation (Q10, Delivered Customers `<= 2018-08-31`)
| Segment | Customers | % Customers | Revenue (`R$`) | % Revenue | Avg Spend (`R$`) |
|---|---:|---:|---:|---:|---:|
| One-Time Older / Low-Spend | 64,803 | 69.41% | `5,708,554.16` | 43.18% | `88.09` |
| **One-Time High-Value (`>= R$ 250`)** | **10,032** | **10.75%** | **`5,395,302.52`** | **40.81%** | **`537.81`** |
| One-Time Recent (`<= 90d`) | 15,722 | 16.84% | `1,389,232.68` | 10.51% | `88.36` |
| **Loyal High-Value Repeat (`>=24h`, `>= R$ 300`)** | **555** | **0.59%** | **`312,132.95`** | **2.36%** | **`562.40`** |
| Standard Multi-Day Repeat | 1,436 | 1.54% | `224,641.40` | 1.70% | `156.44` |
| Sub-24h Split-Order Repeat | 810 | 0.87% | `191,634.40` | 1.45% | `236.59` |

*(Total reconciles cleanly: `93,358` customers, `R$ 13,221,498.11` delivered merchandise revenue.)*

---

## 4. Delivery & Operations (Q11–Q15)

- **Overall SLA (`96,184` evaluated core-window orders — Q11):**
  - **On-Time:** **89,653 (`93.21%`)** | **Late:** **6,531 (`6.79%`)**
  - **Average actual delivery time:** **`12.54` days** (median: **`10.21` days**)
  - **Average estimated delivery window:** **`23.65` days** (average calendar delay: **`-11.81` days**, meaning Olist pads estimates aggressively to look on-time!).
- **Major Operational Crisis in Q1 2018 (Q12):** Late deliveries spiked sharply during **`2017-11` (`12.40%`, avg review `3.99`)**, **`2018-02` (`14.13%`, avg review `3.88`)**, and peaked in **`2018-03` (`18.96%`, avg review `3.81`)**, before recovering dramatically by **`2018-06` (`1.16%`, `9.24` avg days, avg review `4.31`)** and **`2018-08` (`7.73` avg days!)**.
- **Regional Inequality (Q13, states `>= 200` orders):**
  - Worst late rates: **AL (`21.46%`, `24.52` days, `3.85`★)**, **MA (`17.53%`, `3.83`★)**, **SE (`15.36%`)**, **PI (`13.89%`)**, **CE (`13.83%`)**, **BA (`12.17%`)**, and **RJ (`12.14%` across 12,310 orders!)**.
  - Best large states: **PR (`4.06%`, `4.24`★)**, **SP (`4.50%`, `8.74` days, `4.25`★)**, and **MG (`4.59%`, `4.19`★)**.
- **Same-State vs. Interstate Advantage (Q14):**
  - Same-state (`34,599` orders): **`7.92` avg days**, **`4.51%` late**, **`4.26`★**
  - Interstate (`61,585` orders): **`15.13` avg days** *(nearly **2× slower!**)*, **`8.07%` late**, **`4.10`★**.

---

## 5. Product, Seller Concentration & Payments (Q16–Q20)

- **Top Categories (Q16, delivered merchandise revenue):**
  1. `health_beauty`: **`R$ 1,233,131.72` (9.33%)**
  2. `watches_gifts`: **`R$ 1,166,176.98` (8.82%)**
  3. `bed_bath_table`: **`R$ 1,023,434.76` (7.74%)** *(highest order volume: 9,272 orders!)*
  4. `sports_leisure`: **`R$ 954,852.55` (7.22%)**
  5. `computers_accessories`: **`R$ 888,724.61` (6.72%)**
  - Top **7 categories** represent **`49.87%`** of revenue; Top **15** represent **`76.34%`**.
- **Low-Performing Categories (Q17):** Bottom 15 categories each contribute `<= 0.03%` (lowest: `security_and_services` `R$ 283.29`, `fashion_childrens_clothes` `R$ 519.95`, `cds_dvds_musicals` `R$ 730.00`).
- **Extreme Seller Pareto Concentration (Q18, `2,970` active delivered sellers):**

| Seller Tier | Sellers | Delivered Orders | Merchandise Revenue (`R$`) | Revenue Share |
|---|---:|---:|---:|---:|
| **Top 1%** | **30** | **21,537** | **`3,427,664.05`** | **25.92%** |
| **Top 1%–5%** | **119** | **23,241** | **`3,588,220.65`** | **27.14%** |
| **Top 5%–10%** | **148** | **14,142** | **`1,857,191.67`** | **14.05%** |
| **Top 10%–20%** | **297** | **16,106** | **`2,006,583.27`** | **15.18%** |
| Bottom 80% | 2,376 | 22,793 | `2,341,838.47` | 17.71% |

  - **Top 5% of sellers (149 sellers) generate `53.06%` of total merchandise revenue!** Top 20% generate **`82.29%`** — textbook 80/20 concentration!
  - **Notable operational risk (Q19):** #5 seller by revenue (`7c67e144...`, `R$ 186,570.05`) has a **`30.70%` late-dispatch rate** and **`3.35`★** avg review score — a clear supplier-management priority!
- **Payment Mix (Q20, delivered orders):** **`credit_card` (`78.46%` of payment value, avg `3.50` installments)**, `boleto` (`17.96%`), `voucher` (`2.22%`), `debit_card` (`1.35%`).

---

## 6. Customer Satisfaction & Delivery Delay Impact (Q21–Q24)

- **Overall Delivered Score (Core Window):** Average **`4.16`★**; **5★** = `59.23%`, **4★** = `19.71%`, **3★** = `8.26%`, **2★** = `3.05%`, **1★** = `9.75%`.
- **On-Time vs. Late (Q23 — Massive Satisfaction Cliff!):**
  - **On Time (`89,662` reviews):** Avg **`4.29`★** | **`9.25%`** negative (1–2★) | **`62.29%`** 5★
  - **Late (`6,406` reviews):** Avg **`2.27`★** *(**-2.02 stars!**)* | **`62.41%`** negative (1–2★, **6.7× higher!**) | **`16.55%`** 5★

| Delivery Delay Bucket (Q24) | All Reviews (`n`) | Avg Score (All) | Post-Delivery Only (`n`) | Avg Score (Post-Deliv.) | % 1–2★ (All) |
|---|---:|---:|---:|---:|---:|
| Early (7+ days) | 75,897 | **4.31** | 73,654 | 4.31 | **8.97%** |
| Early (1–6 days) | 12,474 | 4.18 | 11,849 | 4.18 | 10.61% |
| Exact Due Date | 1,291 | 4.03 | 1,219 | 4.03 | 12.39% |
| Late (1–3 days) | 1,855 | **3.29** | 953 | 3.76 | **32.18%** |
| Late (4–7 days) | 1,756 | **2.10** | 95 | 3.99* | **67.65%** |
| Late (8–14 days) | 1,452 | **1.68** | 1 | 3.00* | **80.03%** |
| Late (15+ days) | 1,343 | **1.73** | **0** | *N/A* | **78.26%** |

*\*Critical Methodological Insight:* For severely late orders (**8–14** and **15+ days** late), Olist sent the review survey **before the package arrived** (`1,451/1,452` and `1,343/1,343` reviews!). That explains why "post-delivery only" scores look artificially high on late buckets (small/zero sample sizes) — an **essential** interview caveat showing survey-timing bias.

---

## 7. Key Limitations to State Transparently

1. **No profitability / cost data:** COGS, carrier costs, commission/take rates, taxes, and ad spend are absent. Never equate GMV or `payment_value` with profit.
2. **No discount/promo attribution or website clickstream funnel:** `voucher` is a payment method, not necessarily a promotional discount.
3. **Very low repeat rate (`3.00%` raw, `2.13%` multi-day):** Limits predictive CLV modeling and requires custom RFM segmentation buckets rather than naive quintiles.
4. **Automated pre-delivery review bias:** `8,320` reviews across the dataset (and 100% of `15+ day` late orders) were triggered prior to delivery.
5. **Multi-seller review sharing:** `1,278` multi-seller orders share one order-level review score, which slightly blurs individual seller blame.
