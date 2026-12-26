"""
Analysis 4: Seller and Category Performance
-------------------------------------------
Analyzes seller revenue concentration (Pareto Top 1%, 5%, 10%, 20%),
late dispatch vs. review scores, and category delivery/satisfaction metrics.

Attribution Note: Multi-seller orders (1,278) share a single order-level
review score; seller review averages therefore reflect shared order-level
feedback rather than isolated item-level ratings.

Usage (from project root):
    python analysis/04_seller_category_analysis.py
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
    print("ANALYSIS 4: SELLER AND CATEGORY PERFORMANCE")
    print("=" * 75)
    apply_theme()

    # 1. Load seller performance view (active delivered sellers)
    sellers = query_df(
        """
        SELECT seller_id, seller_city, seller_state,
               delivered_items_sold, delivered_orders, canceled_orders,
               active_months, merchandise_revenue, freight_revenue,
               gross_merchandise_value, late_dispatch_pct, late_delivery_pct,
               avg_order_review_score
        FROM analytics.vw_seller_performance
        WHERE delivered_orders > 0
        ORDER BY merchandise_revenue DESC, seller_id ASC;
        """
    )
    assert sellers["seller_id"].is_unique
    n_sellers = len(sellers)
    total_seller_rev = float(sellers["merchandise_revenue"].sum())

    sellers["seller_rank"] = np.arange(1, n_sellers + 1)
    sellers["cum_seller_pct"] = sellers["seller_rank"] / n_sellers * 100
    sellers["cum_rev_pct"] = sellers["merchandise_revenue"].cumsum() / total_seller_rev * 100
    sellers["rev_share_pct"] = (sellers["merchandise_revenue"] / total_seller_rev * 100).round(4)

    # Concentration tiers (Top 1%, 1-5%, 5-10%, 10-20%, Bottom 80%)
    c1 = int(np.ceil(n_sellers * 0.01))
    c5 = int(np.ceil(n_sellers * 0.05))
    c10 = int(np.ceil(n_sellers * 0.10))
    c20 = int(np.ceil(n_sellers * 0.20))

    sellers["seller_tier"] = np.select(
        [
            sellers["seller_rank"] <= c1,
            sellers["seller_rank"] <= c5,
            sellers["seller_rank"] <= c10,
            sellers["seller_rank"] <= c20,
        ],
        ["Top 1%", "Top 1%–5%", "Top 5%–10%", "Top 10%–20%"],
        default="Bottom 80%",
    )
    tier_order = ["Top 1%", "Top 1%–5%", "Top 5%–10%", "Top 10%–20%", "Bottom 80%"]
    tiers = (
        sellers.groupby("seller_tier", as_index=False)
        .agg(
            seller_count=("seller_id", "size"),
            delivered_orders=("delivered_orders", "sum"),
            merchandise_revenue=("merchandise_revenue", "sum"),
        )
    )
    tiers["sort_idx"] = tiers["seller_tier"].apply(tier_order.index)
    tiers = tiers.sort_values("sort_idx").drop(columns=["sort_idx"]).reset_index(drop=True)
    tiers["revenue_share_pct"] = (tiers["merchandise_revenue"] / total_seller_rev * 100).round(2)
    tiers["cum_revenue_share_pct"] = tiers["revenue_share_pct"].cumsum().round(2)

    top1_share = float(sellers.loc[sellers["seller_rank"] <= c1, "merchandise_revenue"].sum() / total_seller_rev * 100)
    top5_share = float(sellers.loc[sellers["seller_rank"] <= c5, "merchandise_revenue"].sum() / total_seller_rev * 100)
    top10_share = float(sellers.loc[sellers["seller_rank"] <= c10, "merchandise_revenue"].sum() / total_seller_rev * 100)
    top20_share = float(sellers.loc[sellers["seller_rank"] <= c20, "merchandise_revenue"].sum() / total_seller_rev * 100)
    print(f"  [OK] Active sellers: {n_sellers:,} | Top 1%: {top1_share:.2f}% | Top 5%: {top5_share:.2f}% | Top 10%: {top10_share:.2f}% | Top 20%: {top20_share:.2f}%")

    # 2. Load category performance view (delivered orders, all history)
    cats = query_df(
        """
        SELECT product_category_display, items_sold, distinct_orders,
               merchandise_revenue, freight_revenue, gross_merchandise_value,
               avg_item_price, late_delivery_pct, avg_order_review_score,
               revenue_share_pct
        FROM analytics.vw_category_performance
        ORDER BY merchandise_revenue DESC;
        """
    )
    # Reconcile seller vs category total delivered merchandise revenue
    assert round(float(cats["merchandise_revenue"].sum()), 2) == round(total_seller_rev, 2), \
        "Seller & category merchandise totals must match!"

    # Active seller subset for scatter plot (min 50 delivered orders for statistical stability)
    active_50 = sellers.loc[sellers["delivered_orders"] >= 50].dropna(
        subset=["late_dispatch_pct", "avg_order_review_score"]
    ).copy()

    # Save tables
    save_table(tiers, "04_seller_concentration_tiers.csv")
    save_table(sellers.head(20), "04_top20_sellers.csv")
    save_table(active_50, "04_sellers_min50_orders.csv")
    save_table(cats, "04_category_performance.csv")

    # --- CHART 17: Seller Pareto Curve ---
    fig, ax = plt.subplots(figsize=(10.2, 5.2))
    ax.plot(sellers["cum_seller_pct"], sellers["cum_rev_pct"], color=PALETTE["primary"], linewidth=2.5, label="Actual Cumulative Revenue Share")
    ax.plot([0, 100], [0, 100], linestyle="--", color=PALETTE["neutral"], linewidth=1.2, label="Perfect Equality Line")
    ax.fill_between(sellers["cum_seller_pct"], sellers["cum_rev_pct"], sellers["cum_seller_pct"], color=PALETTE["secondary"], alpha=0.10)
    for pct, share in [(5, top5_share), (10, top10_share), (20, top20_share)]:
        ax.scatter([pct], [share], color=PALETTE["accent"], zorder=5, s=45)
        ax.annotate(f"Top {pct}%:\n{share:.1f}% rev", xy=(pct, share), xytext=(pct + 6, share - 8),
                    arrowprops=dict(arrowstyle="->", color=PALETTE["accent"], lw=1.0), fontsize=8.5, fontweight="bold")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 103)
    make_pct_axis(ax.xaxis)
    make_pct_axis(ax.yaxis)
    ax.set_xlabel("Cumulative Share of Active Sellers (%)")
    ax.set_ylabel("Cumulative Share of Merchandise Revenue (%)")
    ax.legend(loc="lower right")
    add_title_subtitle(
        fig, ax,
        "Seller Revenue Pareto Curve (Lorenz Concentration)",
        f"n = {n_sellers:,} active sellers | Top 5% ({c5} sellers) drive {top5_share:.1f}% of delivered merchandise revenue",
    )
    save_chart(fig, "17_seller_pareto_curve.png")

    # --- CHART 18: Seller Revenue Concentration by Tier ---
    fig, ax = plt.subplots(figsize=(9.5, 4.9))
    bars = ax.bar(tiers["seller_tier"], tiers["revenue_share_pct"],
                  color=[PALETTE["primary"], PALETTE["secondary"], "#5499C7", "#7FB3D5", PALETTE["neutral"]], width=0.62)
    for b, share, cnt in zip(bars, tiers["revenue_share_pct"], tiers["seller_count"]):
        ax.text(b.get_x() + b.get_width() / 2, share + 0.7,
                f"{share:.1f}%\n({cnt:,} sellers)", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.set_ylim(0, tiers["revenue_share_pct"].max() * 1.25)
    make_pct_axis(ax.yaxis)
    ax.set_ylabel("Share of Total Merchandise Revenue (%)")
    ax.set_xlabel("Seller Revenue Tier")
    add_title_subtitle(
        fig, ax,
        "Delivered Merchandise Revenue Share by Seller Tier",
        "Bottom 80% of sellers (2,376) generate only 17.7% of total revenue",
    )
    save_chart(fig, "18_seller_revenue_concentration.png")

    # --- CHART 19: Top 10 Categories — Revenue vs Average Review Score ---
    top10 = cats.head(10).iloc[::-1].copy()
    fig, ax = plt.subplots(figsize=(10.5, 5.6))
    c_cols = [PALETTE["danger"] if r < 4.0 else PALETTE["primary"] for r in top10["avg_order_review_score"]]
    bars = ax.barh(top10["product_category_display"], top10["merchandise_revenue"], color=c_cols, height=0.68)
    for b, rev, score in zip(bars, top10["merchandise_revenue"], top10["avg_order_review_score"]):
        ax.text(rev + total_seller_rev * 0.0012, b.get_y() + b.get_height() / 2,
                f"R$ {rev/1e3:.0f}k  |  {score:.2f} ★", va="center", fontsize=8.5, color=PALETTE["text"])
    ax.set_xlim(0, top10["merchandise_revenue"].max() * 1.26)
    make_brl_axis(ax.xaxis)
    ax.set_xlabel("Merchandise Revenue (R$, delivered orders | Red = avg review < 4.0★)")
    add_title_subtitle(
        fig, ax,
        "Top 10 Categories by Revenue Highlighting Review Score Risk",
        "bed_bath_table (3.92★) and furniture_decor (3.95★) carry lower ratings despite top-6 revenue scale",
    )
    save_chart(fig, "19_top10_categories_rev_vs_review.png")

    # --- CHART 20: Category Late Delivery Rate (Min 200 Delivered Orders) ---
    cat200 = cats.loc[cats["distinct_orders"] >= 200].sort_values("late_delivery_pct", ascending=False).head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10.4, 6.0))
    bars = ax.barh(cat200["product_category_display"], cat200["late_delivery_pct"], color=PALETTE["accent"], height=0.70)
    for b, pct, rev_score, n_ord in zip(bars, cat200["late_delivery_pct"], cat200["avg_order_review_score"], cat200["distinct_orders"]):
        ax.text(pct + 0.18, b.get_y() + b.get_height() / 2,
                f"{pct:.1f}%  ({rev_score:.2f}★, n={n_ord:,})", va="center", fontsize=8.1)
    ax.set_xlim(0, cat200["late_delivery_pct"].max() * 1.32)
    make_pct_axis(ax.xaxis)
    ax.set_xlabel("Late Delivery Rate (%)")
    add_title_subtitle(
        fig, ax,
        "Top 15 Categories by Late Delivery Rate (≥ 200 Orders)",
        "audio (11.8%), home_confort (9.5%), and office_furniture (8.1% / 3.51★) show elevated SLA risk",
    )
    save_chart(fig, "20_category_delivery_performance.png")

    # --- CHART 21: Seller Performance Scatter (Late Dispatch % vs Avg Review Score) ---
    fig, ax = plt.subplots(figsize=(10.4, 5.8))
    sizes = np.clip(active_50["merchandise_revenue"] / 350.0, 25, 650)
    sc = ax.scatter(
        active_50["late_dispatch_pct"],
        active_50["avg_order_review_score"],
        s=sizes,
        c=active_50["merchandise_revenue"],
        cmap="Blues",
        alpha=0.72,
        edgecolors="#1B4F72",
        linewidth=0.6,
    )
    # Highlight top-5 revenue seller risk if present
    risk_seller = active_50.loc[active_50["seller_rank"] <= 5].sort_values("late_dispatch_pct", ascending=False).head(1)
    if len(risk_seller):
        rs = risk_seller.iloc[0]
        ax.scatter([rs["late_dispatch_pct"]], [rs["avg_order_review_score"]], s=float(sizes.loc[risk_seller.index[0]]),
                   facecolors="none", edgecolors=PALETTE["danger"], linewidth=2.2, zorder=6)
        ax.annotate(
            f"Top-5 Risk Seller #{int(rs['seller_rank'])}\n{rs['seller_id'][:8]}...\nR$ {rs['merchandise_revenue']/1e3:.0f}k | {rs['late_dispatch_pct']:.1f}% late dispatch",
            xy=(rs["late_dispatch_pct"], rs["avg_order_review_score"]),
            xytext=(rs["late_dispatch_pct"] - 11, rs["avg_order_review_score"] - 0.55),
            arrowprops=dict(arrowstyle="->", color=PALETTE["danger"], lw=1.3),
            fontsize=8.2, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#FDEDEC", edgecolor=PALETTE["danger"], lw=0.8),
        )
    ax.axhline(4.16, color=PALETTE["neutral"], linestyle="--", linewidth=1.0, label="Marketplace Avg Review (4.16★)")
    ax.set_xlabel("Seller Late Dispatch Rate (%, carrier date > shipping limit date)")
    ax.set_ylabel("Avg Order-Level Review Score (1–5 Stars)")
    ax.set_ylim(2.4, 4.9)
    make_pct_axis(ax.xaxis)
    ax.legend(loc="lower left")
    cbar = fig.colorbar(sc, ax=ax, pad=0.02)
    cbar.set_label("Seller Merchandise Revenue (R$)")
    add_title_subtitle(
        fig, ax,
        "Seller Late Dispatch Rate vs. Avg Review Score (≥ 50 Delivered Orders)",
        f"n = {len(active_50):,} sellers | Bubble size & color = merchandise revenue | Shared order-level reviews on multi-seller orders",
    )
    save_chart(fig, "21_seller_performance_scatter.png")

    return {
        "active_sellers": n_sellers,
        "top1_share": round(top1_share, 2),
        "top5_share": round(top5_share, 2),
        "top10_share": round(top10_share, 2),
        "top20_share": round(top20_share, 2),
        "top_category": str(cats.iloc[0]["product_category_display"]),
    }


if __name__ == "__main__":
    run()
