# Portfolio Screenshot Capture Guide

No Power BI Desktop or Excel dashboard screenshots exist in this repository yet (`assets/screenshots/` is intentionally empty — **no fabricated or synthetic previews are included**).

Follow this guide to capture crisp `1920×1080` (or `16:9`) screenshots from the real deliverables and embed them cleanly in `README.md`.

---

## 1. Required Screenshots (8 Images)

Save each file inside `assets/screenshots/` using the exact suggested filename below:

| # | Deliverable & Page | Suggested Filename | What to Ensure Before Capturing |
|---|---|---|---|
| 1 | **Power BI — Page 1 (`1. Executive Overview`)** | `pbi_01_executive_overview.png` | Core window active (`2017-01`–`2018-08`), no slicer filter selected, KPI cards showing `R$ 13.18M`, `R$ 15.37M`, `96,211`, `93,104`, `3.00%`, `6.79%`. |
| 2 | **Power BI — Page 2 (`2. Revenue & Growth`)** | `pbi_02_revenue_growth.png` | Verify November 2017 peak visible, clean axis labels, no 2016 distortion. |
| 3 | **Power BI — Page 3 (`3. Customer & Retention`)** | `pbi_03_customer_retention.png` | Show repeat vs `>=24h` metrics, cohort matrix (`M0–M6`), and caveat box. |
| 4 | **Power BI — Page 4 (`4. Delivery & Satisfaction`)** | `pbi_04_delivery_satisfaction.png` | Show SLA trends, delay buckets, state comparison, and pre-delivery survey bias note. |
| 5 | **Power BI — Page 5 (`5. Seller & Category`)** | `pbi_05_seller_category.png` | Show Top sellers leaderboard, category SLA vs rating, and concentration view. |
| 6 | **Power BI — Page 6 (`6. Recommendations`)** | `pbi_06_recommendations.png` | Ensure all 5 recommendation cards and illustrative-scenario labels are legible. |
| 7 | **Power BI — Page 7 (`7. Reconciliation & Audit`)** | `pbi_07_reconciliation_audit.png` | Capture all **10 live `PASS` DAX cards** clearly. |
| 8 | **Excel — `Executive Dashboard` tab** | `excel_01_executive_dashboard.png` | Set zoom to fit cleanly (~75–90%), hide formula bar/ribbon (`Ctrl+Shift+F1`) for a crisp executive view. |

---

## 2. Clean Capture Tips (Windows)

1. Open Power BI Desktop → click **View → Fit to page** (`Ctrl+Alt+H` to collapse Filters pane if you want full canvas width; keep the core-window filter clearly visible on Page 1 or Page 7 if helpful).
2. Press **`Win + Shift + S`** (Snipping Tool) → select the `16:9` report canvas precisely (exclude Windows taskbar).
3. In Excel, open `excel/E-Commerce_Executive_Analytics.xlsx`, verify formulas recalculated cleanly, select `Executive Dashboard`, and capture the KPI cards + 5 charts + key observations cleanly.

---

## 3. Ready-to-Paste `README.md` Snippet

Once all 8 PNG files are saved inside `assets/screenshots/`, replace the Visual Preview block in `README.md` with:

```markdown
## Dashboard Preview

### Power BI — Executive Overview & Live Audit
![Power BI Executive Overview](assets/screenshots/pbi_01_executive_overview.png)

| Revenue & Growth | Customer & Retention |
|---|---|
| ![Power BI Revenue & Growth](assets/screenshots/pbi_02_revenue_growth.png) | ![Power BI Customer & Retention](assets/screenshots/pbi_03_customer_retention.png) |

| Delivery & Satisfaction | Seller & Category |
|---|---|
| ![Power BI Delivery & Satisfaction](assets/screenshots/pbi_04_delivery_satisfaction.png) | ![Power BI Seller & Category](assets/screenshots/pbi_05_seller_category.png) |

| Recommendations | Reconciliation & Audit (`10 / 10 PASS`) |
|---|---|
| ![Power BI Recommendations](assets/screenshots/pbi_06_recommendations.png) | ![Power BI Reconciliation Audit](assets/screenshots/pbi_07_reconciliation_audit.png) |

### Microsoft Excel — Executive Dashboard
![Excel Executive Dashboard](assets/screenshots/excel_01_executive_dashboard.png)
```

*(Optionally also verify each page visually before pushing to GitHub — especially Power BI Pages 2–6, which have not yet been independently visually inspected beyond Pages 1 and 7.)*
