"""
Analysis 1: Revenue and Growth (Core Window: January 2017 - August 2018)
-------------------------------------------------------------------------
Queries PostgreSQL analytics views directly to analyze monthly revenue,
freight, GMV, payment value, order volume, AOV, MoM growth, seasonality,
and category revenue concentration.

Usage (from project root):
    python analysis/01_revenue_growth_analysis.py
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from analysis.utils.db_connection import query_df
from analysis.utils.plotting import (
    PALETTE,
    add_title_subtitle,
    apply_theme,
    make_brl_axis,
    make_pct_axis,
    save_chart,
    save_table,
)


def run() -> dict:
    print("\n" + "=" * 75)
    print("ANALYSIS 1: REVENUE AND GROWTH (2017-01 to 2018-08)")
    print("=" * 75)
    apply_theme()

    # 1. Load monthly performance (core window)
    monthly = query_df(
        """
        SELECT purchase_year_month, purchase_year, purchase_quarter,
               delivered_orders, unique_customers, items_sold,
               merchandise_revenue, freight_revenue, gross_merchandise_value,
               payment_value, aov_merchandise, aov_gmv, avg_review_score,
               mom_merchandise_growth_pct, mom_orders_growth_pct
        FROM analytics.vw_monthly_performance
        WHERE is_core_window = TRUE
        ORDER BY purchase_year_month;
        """
    )

    # Validation checks
    assert len(monthly) == 20, f"Expected 20 core months, got {len(monthly)}"
    assert monthly["purchase_year_month"].min() == "2017-01"
    assert monthly["purchase_year_month"].max() == "2018-08"
    assert monthly["merchandise_revenue"].isna().sum() == 0

    # Add revenue contribution % and cumulative revenue
    total_merch = float(monthly["merchandise_revenue"].sum())
    total_freight = float(monthly["freight_revenue"].sum())
    total_gmv = float(monthly["gross_merchandise_value"].sum())
    total_pay = float(monthly["payment_value"].sum())
    total_orders = int(monthly["delivered_orders"].sum())

    monthly["revenue_share_pct"] = (monthly["merchandise_revenue"] / total_merch * 100).round(2)
    monthly["cumulative_merch_revenue"] = monthly["merchandise_revenue"].cumsum().round(2)
    monthly["rev_rank"] = monthly["merchandise_revenue"].rank(ascending=False, method="min").astype(int)

    # 2. Verify order-grain financial reconciliation directly against vw_order_summary
    check_df = query_df(
        """
        SELECT
            COUNT(*) AS row_count,
            COUNT(DISTINCT order_id) AS unique_orders,
            SUM(product_value) AS sum_merch,
            SUM(freight_value) AS sum_freight,
            SUM(total_order_merchandise_value) AS sum_gmv,
            SUM(COALESCE(payment_value, 0)) AS sum_payment,
            COUNT(DISTINCT customer_unique_id) AS unique_customers
        FROM analytics.vw_order_summary
        WHERE order_status = 'delivered' AND is_core_window = TRUE;
        """
    )
    row_c = int(check_df.loc[0, "row_count"])
    uniq_o = int(check_df.loc[0, "unique_orders"])
    assert row_c == uniq_o == total_orders, "Duplicate orders or mismatch vs monthly view!"
    assert round(float(check_df.loc[0, "sum_merch"]), 2) == round(total_merch, 2)
    assert round(float(check_df.loc[0, "sum_gmv"]), 2) == round(total_gmv, 2)
    assert round(float(check_df.loc[0, "sum_payment"]), 2) == round(total_pay, 2)
    print(f"  [OK] Financial reconciliation passed: merch=R$ {total_merch:,.2f} | orders={total_orders:,}")

    # 3. KPI summary table
    peak_row = monthly.loc[monthly["merchandise_revenue"].idxmax()]
    kpi_df = pd.DataFrame(
        [
            {"metric": "Core Window Start", "value": "2017-01"},
            {"metric": "Core Window End", "value": "2018-08"},
            {"metric": "Months Analyzed", "value": 20},
            {"metric": "Delivered Orders", "value": total_orders},
            {"metric": "Unique Customers (customer_unique_id)", "value": int(check_df.loc[0, "unique_customers"])},
            {"metric": "Items Sold", "value": int(monthly["items_sold"].sum())},
            {"metric": "Merchandise Revenue (R$, price only)", "value": round(total_merch, 2)},
            {"metric": "Freight Revenue (R$)", "value": round(total_freight, 2)},
            {"metric": "Gross Merchandise Value (R$, price+freight)", "value": round(total_gmv, 2)},
            {"metric": "Payment Value (R$, recorded payments)", "value": round(total_pay, 2)},
            {"metric": "AOV - Merchandise (R$)", "value": round(total_merch / total_orders, 2)},
            {"metric": "AOV - GMV (R$)", "value": round(total_gmv / total_orders, 2)},
            {"metric": "Peak Month (Revenue & Orders)", "value": str(peak_row["purchase_year_month"])},
            {"metric": "Peak Month Merchandise Revenue (R$)", "value": round(float(peak_row["merchandise_revenue"]), 2)},
            {"metric": "Peak Month Delivered Orders", "value": int(peak_row["delivered_orders"])},
        ]
    )

    # 4. Day-of-week seasonality
    weekday = query_df(
        """
        SELECT d.day_of_week_iso, d.day_name,
               CASE WHEN d.is_weekend THEN 'Weekend' ELSE 'Weekday' END AS day_type,
               COUNT(*) AS delivered_orders,
               SUM(os.product_value) AS merchandise_revenue,
               SUM(os.total_order_merchandise_value) AS gmv,
               ROUND(AVG(os.product_value), 2) AS aov_merchandise
        FROM analytics.vw_order_summary os
        JOIN warehouse.dim_date d ON os.purchase_date = d.full_date
        WHERE os.order_status = 'delivered' AND os.is_core_window = TRUE
        GROUP BY d.day_of_week_iso, d.day_name, d.is_weekend
        ORDER BY d.day_of_week_iso;
        """
    )
    weekday["order_share_pct"] = (weekday["delivered_orders"] / total_orders * 100).round(2)
    weekday["revenue_share_pct"] = (weekday["merchandise_revenue"] / total_merch * 100).round(2)

    # 5. Category revenue contribution (core window computed explicitly from fact_order_items)
    categories = query_df(
        """
        SELECT
            p.product_category_display,
            COUNT(*) AS items_sold,
            COUNT(DISTINCT oi.order_id) AS distinct_orders,
            SUM(oi.price) AS merchandise_revenue,
            SUM(oi.freight_value) AS freight_revenue,
            SUM(oi.price + oi.freight_value) AS gmv,
            ROUND(AVG(oi.price), 2) AS avg_item_price
        FROM warehouse.fact_order_items oi
        JOIN warehouse.fact_orders o ON oi.order_id = o.order_id
        JOIN warehouse.dim_product p ON oi.product_id = p.product_id
        WHERE o.order_status = 'delivered' AND o.is_core_window = TRUE
        GROUP BY p.product_category_display
        ORDER BY merchandise_revenue DESC;
        """
    )
    categories["revenue_share_pct"] = (categories["merchandise_revenue"] / total_merch * 100).round(2)
    categories["cumulative_share_pct"] = categories["revenue_share_pct"].cumsum().round(2)

    # Verify sum matches core merchandise revenue exactly
    cat_sum = round(float(categories["merchandise_revenue"].sum()), 2)
    assert cat_sum == round(total_merch, 2), f"Category sum {cat_sum} != total {total_merch}"

    # Top-10 concentration metric
    top10_share = float(categories.head(10)["merchandise_revenue"].sum() / total_merch * 100)
    print(f"  [OK] Top 10 categories account for {top10_share:.2f}% of core merchandise revenue")

    # Save tables
    save_table(kpi_df, "01_revenue_kpis.csv")
    save_table(monthly, "01_monthly_revenue_growth.csv")
    save_table(weekday, "01_seasonality_weekday.csv")
    save_table(categories, "01_category_revenue_contribution.csv")

    # --- CHART 1: Monthly Merchandise Revenue vs GMV ---
    fig, ax = plt.subplots(figsize=(11, 5.2))
    x = np.arange(len(monthly))
    ax.plot(x, monthly["gross_merchandise_value"], marker="o", linewidth=2.2,
            color=PALETTE["secondary"], label="GMV (Price + Freight)")
    ax.plot(x, monthly["merchandise_revenue"], marker="o", linewidth=2.5,
            color=PALETTE["primary"], label="Merchandise Revenue (Price Only)")
    ax.fill_between(x, monthly["merchandise_revenue"], monthly["gross_merchandise_value"],
                    color=PALETTE["secondary"], alpha=0.12, label="Freight Component")

    peak_idx = int(monthly["merchandise_revenue"].idxmax())
    ax.annotate(
        f"Peak: Nov 2017\nR$ {peak_row['merchandise_revenue']/1e3:.1f}k merch",
        xy=(peak_idx, peak_row["merchandise_revenue"]),
        xytext=(peak_idx - 3.6, peak_row["merchandise_revenue"] * 0.80),
        arrowprops=dict(arrowstyle="->", color=PALETTE["accent"], lw=1.4),
        fontsize=9, fontweight="bold", color=PALETTE["text"],
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFF8EE", edgecolor=PALETTE["accent"], lw=0.8),
    )

    ax.set_xticks(x)
    ax.set_xticklabels(monthly["purchase_year_month"], rotation=45, ha="right")
    ax.set_ylim(0, monthly["gross_merchandise_value"].max() * 1.15)
    make_brl_axis(ax.yaxis)
    ax.set_ylabel("Revenue (R$)")
    ax.set_xlabel("Purchase Month")
    ax.legend(loc="upper left")
    add_title_subtitle(
        fig, ax,
        "Monthly Merchandise Revenue & GMV (Jan 2017 – Aug 2018)",
        f"Delivered orders only | Total Merchandise: R$ {total_merch/1e6:.2f}M | Total GMV: R$ {total_gmv/1e6:.2f}M",
    )
    save_chart(fig, "01_monthly_revenue_trend.png")

    # --- CHART 2: Monthly Order Volume ---
    fig, ax = plt.subplots(figsize=(11, 4.9))
    ax.plot(x, monthly["delivered_orders"], marker="o", linewidth=2.5, color=PALETTE["primary"])
    ax.fill_between(x, 0, monthly["delivered_orders"], color=PALETTE["primary"], alpha=0.08)
    ax.annotate(
        f"Peak: {int(peak_row['delivered_orders']):,} orders",
        xy=(peak_idx, peak_row["delivered_orders"]),
        xytext=(peak_idx - 3.8, peak_row["delivered_orders"] * 0.90),
        arrowprops=dict(arrowstyle="->", color=PALETTE["accent"], lw=1.3),
        fontsize=9, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFF8EE", edgecolor=PALETTE["accent"], lw=0.8),
    )
    ax.set_xticks(x)
    ax.set_xticklabels(monthly["purchase_year_month"], rotation=45, ha="right")
    ax.set_ylim(0, monthly["delivered_orders"].max() * 1.16)
    ax.yaxis.set_major_formatter(lambda v, p: f"{v:,.0f}")
    ax.set_ylabel("Delivered Orders")
    ax.set_xlabel("Purchase Month")
    add_title_subtitle(
        fig, ax,
        "Monthly Delivered Order Volume (Jan 2017 – Aug 2018)",
        f"Total Delivered Orders: {total_orders:,} | Average Order Value (Merchandise): R$ {total_merch/total_orders:.2f}",
    )
    save_chart(fig, "02_monthly_order_volume.png")

    # --- CHART 3: Month-over-Month Merchandise Revenue Growth (%) ---
    mom = monthly.dropna(subset=["mom_merchandise_growth_pct"]).copy()
    fig, ax = plt.subplots(figsize=(11, 5.0))
    colors = [PALETTE["success"] if v >= 0 else PALETTE["danger"] for v in mom["mom_merchandise_growth_pct"]]
    xmom = np.arange(len(mom))
    bars = ax.bar(xmom, mom["mom_merchandise_growth_pct"], color=colors, width=0.68)
    ax.axhline(0, color="#334155", linewidth=0.9)
    for b, val in zip(bars, mom["mom_merchandise_growth_pct"]):
        va = "bottom" if val >= 0 else "top"
        offset = 2.0 if val >= 0 else -2.0
        ax.text(b.get_x() + b.get_width() / 2, val + offset, f"{val:+.0f}%",
                ha="center", va=va, fontsize=7.6, color=PALETTE["text"])
    ax.set_xticks(xmom)
    ax.set_xticklabels(mom["purchase_year_month"], rotation=45, ha="right")
    ax.set_ylim(mom["mom_merchandise_growth_pct"].min() - 15, mom["mom_merchandise_growth_pct"].max() + 18)
    make_pct_axis(ax.yaxis)
    ax.set_ylabel("MoM Revenue Growth (%)")
    ax.set_xlabel("Purchase Month (2017-01 omitted: first month of core window)")
    add_title_subtitle(
        fig, ax,
        "Month-over-Month Merchandise Revenue Growth (%)",
        "Rapid 2017 ramp-up & Nov 2017 spike (+52%), followed by post-holiday contraction (-27%) and 2018 stabilization",
    )
    save_chart(fig, "03_mom_revenue_growth.png")

    # --- CHART 4: Top 15 Categories Revenue Contribution ---
    top15 = categories.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    bars = ax.barh(top15["product_category_display"], top15["merchandise_revenue"], color=PALETTE["primary"], height=0.72)
    for b, rev, share in zip(bars, top15["merchandise_revenue"], top15["revenue_share_pct"]):
        ax.text(rev + total_merch * 0.0012, b.get_y() + b.get_height() / 2,
                f"R$ {rev/1e3:.0f}k ({share:.1f}%)", va="center", fontsize=8.5, color=PALETTE["text"])
    ax.set_xlim(0, top15["merchandise_revenue"].max() * 1.24)
    make_brl_axis(ax.xaxis)
    ax.set_xlabel("Merchandise Revenue (R$, excl. freight)")
    add_title_subtitle(
        fig, ax,
        "Top 15 Product Categories by Merchandise Revenue",
        f"Jan 2017 – Aug 2018 delivered orders | Top 10 categories drive {top10_share:.1f}% of revenue",
    )
    save_chart(fig, "04_category_revenue_contribution.png")

    # --- CHART 5: Weekday vs Weekend Order Seasonality ---
    fig, ax = plt.subplots(figsize=(9.8, 4.9))
    bar_colors = [PALETTE["primary"] if t == "Weekday" else PALETTE["accent"] for t in weekday["day_type"]]
    bars = ax.bar(weekday["day_name"], weekday["merchandise_revenue"], color=bar_colors, width=0.62)
    for b, rev, share in zip(bars, weekday["merchandise_revenue"], weekday["order_share_pct"]):
        ax.text(b.get_x() + b.get_width() / 2, rev + weekday["merchandise_revenue"].max() * 0.018,
                f"R$ {rev/1e6:.2f}M\n({share:.1f}% ord.)", ha="center", va="bottom", fontsize=8.2, color=PALETTE["text"])
    ax.set_ylim(0, weekday["merchandise_revenue"].max() * 1.20)
    make_brl_axis(ax.yaxis)
    ax.set_ylabel("Total Merchandise Revenue (R$)")
    ax.set_xlabel("Day of Week (Weekday = Navy | Weekend = Amber)")
    add_title_subtitle(
        fig, ax,
        "Revenue & Order Share by Day of Week",
        "Jan 2017 – Aug 2018 delivered orders | Weekdays consistently outperform weekends (Monday peak: 16.3%)",
    )
    save_chart(fig, "05_seasonality_day_of_week.png")

    return {
        "total_orders": total_orders,
        "total_merch": total_merch,
        "total_gmv": total_gmv,
        "top10_cat_share": top10_share,
    }


if __name__ == "__main__":
    run()
