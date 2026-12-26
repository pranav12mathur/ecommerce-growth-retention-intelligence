"""
Analysis 2: Customer Retention, Cohort Analysis & RFM Segmentation
------------------------------------------------------------------
Uses `customer_unique_id` (NOT `customer_id`) across delivered orders.
Separately flags <24h repeat orders without assuming they are the same session.

Usage (from project root):
    python analysis/02_customer_retention_analysis.py
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from analysis.utils.db_connection import query_df
from analysis.utils.plotting import (
    PALETTE,
    add_title_subtitle,
    apply_theme,
    make_brl_axis,
    save_chart,
    save_table,
)

# Fixed observation reference date: 1 day after the core window end (2018-08-31)
RFM_OBSERVATION_DATE = pd.Timestamp("2018-09-01")


def run() -> dict:
    print("\n" + "=" * 75)
    print("ANALYSIS 2: CUSTOMER RETENTION, COHORTS & RFM SEGMENTATION")
    print("=" * 75)
    apply_theme()

    # 1. Load customer-level summary view (delivered customers)
    cust = query_df(
        """
        SELECT customer_unique_id, primary_customer_state,
               delivered_orders, total_merchandise_spend, total_freight_spend,
               total_gmv_spend, total_payment_spend, avg_delivered_order_value,
               first_delivered_order_ts, last_delivered_order_ts,
               customer_type_delivered, has_sub_24h_repeat,
               is_true_multiday_repeat, min_repeat_gap_hours, max_repeat_gap_days
        FROM analytics.vw_customer_metrics
        WHERE delivered_orders > 0;
        """
    )

    # Validation checks
    assert cust["customer_unique_id"].is_unique, "Duplicate customer_unique_id in vw_customer_metrics!"
    total_cust = len(cust)
    repeat_raw = int((cust["delivered_orders"] >= 2).sum())
    repeat_gt24 = int(cust["is_true_multiday_repeat"].sum())
    sub24_only = int((cust["has_sub_24h_repeat"] & ~cust["is_true_multiday_repeat"]).sum())
    one_time = int((cust["delivered_orders"] == 1).sum())
    total_rev = float(cust["total_merchandise_spend"].sum())

    print(f"  [OK] Unique delivered customers: {total_cust:,} | Raw repeat: {repeat_raw:,} ({repeat_raw/total_cust*100:.2f}%)")
    print(f"  [OK] Multi-day repeat (>=24h): {repeat_gt24:,} ({repeat_gt24/total_cust*100:.2f}%) | <24h-only: {sub24_only:,}")

    # 2. Retention KPI summary
    retention_summary = pd.DataFrame(
        [
            {"metric": "Unique Delivered Customers (all history)", "value": total_cust},
            {"metric": "One-Time Customers (1 order)", "value": one_time},
            {"metric": "One-Time Share (%)", "value": round(one_time / total_cust * 100, 2)},
            {"metric": "Repeat Customers - Raw (>=2 delivered orders)", "value": repeat_raw},
            {"metric": "Repeat Purchase Rate - Raw (%)", "value": round(repeat_raw / total_cust * 100, 2)},
            {"metric": "Multi-Day Repeat Customers (>=24h gap)", "value": repeat_gt24},
            {"metric": "Repeat Purchase Rate - Multi-Day >=24h (%)", "value": round(repeat_gt24 / total_cust * 100, 2)},
            {"metric": "Sub-24h-Only Repeat Customers", "value": sub24_only},
            {"metric": "Total Delivered Merchandise Revenue (R$)", "value": round(total_rev, 2)},
            {"metric": "RFM Fixed Observation Date", "value": str(RFM_OBSERVATION_DATE.date())},
        ]
    )

    # 3. Purchase frequency distribution
    def _freq_bucket(n: int) -> str:
        if n == 1:
            return "1 order"
        if n == 2:
            return "2 orders"
        if n == 3:
            return "3 orders"
        if n in (4, 5):
            return "4-5 orders"
        return "6+ orders"

    cust["freq_bucket"] = cust["delivered_orders"].apply(_freq_bucket)
    freq_order = ["1 order", "2 orders", "3 orders", "4-5 orders", "6+ orders"]
    freq_df = (
        cust.groupby("freq_bucket", as_index=False)
        .agg(
            customers=("customer_unique_id", "size"),
            merchandise_revenue=("total_merchandise_spend", "sum"),
        )
    )
    freq_df["sort_idx"] = freq_df["freq_bucket"].apply(freq_order.index)
    freq_df = freq_df.sort_values("sort_idx").drop(columns=["sort_idx"]).reset_index(drop=True)
    freq_df["customer_share_pct"] = (freq_df["customers"] / total_cust * 100).round(2)
    freq_df["revenue_share_pct"] = (freq_df["merchandise_revenue"] / total_rev * 100).round(2)

    # 4. Exact inter-purchase interval calculation (all consecutive delivered order gaps)
    ord_ts = query_df(
        """
        SELECT customer_unique_id, order_id, order_purchase_timestamp
        FROM analytics.vw_order_summary
        WHERE order_status = 'delivered'
        ORDER BY customer_unique_id, order_purchase_timestamp, order_id;
        """
    )
    ord_ts["order_purchase_timestamp"] = pd.to_datetime(ord_ts["order_purchase_timestamp"])
    ord_ts["prev_ts"] = ord_ts.groupby("customer_unique_id")["order_purchase_timestamp"].shift(1)
    gaps = ord_ts.dropna(subset=["prev_ts"]).copy()
    gaps["gap_hours"] = (gaps["order_purchase_timestamp"] - gaps["prev_ts"]).dt.total_seconds() / 3600.0
    gaps["gap_days"] = gaps["gap_hours"] / 24.0

    def _gap_bucket(days: float) -> str:
        if days < 1:
            return "< 24 hours"
        if days < 7:
            return "1-6 days"
        if days < 30:
            return "7-29 days"
        if days < 90:
            return "30-89 days"
        if days < 180:
            return "90-179 days"
        return "180+ days"

    gap_order = ["< 24 hours", "1-6 days", "7-29 days", "30-89 days", "90-179 days", "180+ days"]
    gaps["gap_bucket"] = gaps["gap_days"].apply(_gap_bucket)
    gap_summary = (
        gaps.groupby("gap_bucket", as_index=False)
        .agg(gap_count=("gap_days", "size"), median_days=("gap_days", "median"))
    )
    gap_summary["sort_idx"] = gap_summary["gap_bucket"].apply(gap_order.index)
    gap_summary = gap_summary.sort_values("sort_idx").drop(columns=["sort_idx"]).reset_index(drop=True)
    gap_summary["share_pct"] = (gap_summary["gap_count"] / len(gaps) * 100).round(2)
    gap_summary["median_days"] = gap_summary["median_days"].round(2)

    median_all_gap = float(gaps["gap_days"].median())
    median_gt24_gap = float(gaps.loc[gaps["gap_days"] >= 1, "gap_days"].median())
    print(f"  [OK] Repeat gaps: n={len(gaps):,} | median={median_all_gap:.1f}d (all) | median={median_gt24_gap:.1f}d (>=24h)")

    # 5. Cohort retention matrix (core window, observable through M6)
    cohort_raw = query_df(
        """
        SELECT cohort_year_month, month_number, cohort_size, active_customers, retention_rate_pct
        FROM analytics.vw_customer_retention
        WHERE cohort_year_month <= '2018-02' AND month_number BETWEEN 0 AND 6
        ORDER BY cohort_year_month, month_number;
        """
    )
    cohort_pivot = cohort_raw.pivot_table(
        index="cohort_year_month",
        columns="month_number",
        values="retention_rate_pct",
        fill_value=0.0,
    )
    cohort_sizes = cohort_raw.groupby("cohort_year_month")["cohort_size"].max()
    cohort_pivot.columns = [f"M{c}" for c in cohort_pivot.columns]
    cohort_export = cohort_pivot.copy()
    cohort_export.insert(0, "cohort_size", cohort_sizes)
    cohort_export = cohort_export.reset_index()

    # Validate M0 == 100% for every cohort
    assert (cohort_export["M0"] == 100.0).all(), "Cohort M0 retention must be 100%!"
    print(f"  [OK] Cohort matrix validated: {len(cohort_export)} cohorts (2017-01 to 2018-02), all M0 = 100%")

    # 6. Historical RFM segmentation (observation date = 2018-09-01)
    cust["last_delivered_order_ts"] = pd.to_datetime(cust["last_delivered_order_ts"])
    rfm = cust.loc[cust["last_delivered_order_ts"] < RFM_OBSERVATION_DATE].copy()
    rfm["recency_days"] = (RFM_OBSERVATION_DATE - rfm["last_delivered_order_ts"]).dt.days
    rfm["frequency"] = rfm["delivered_orders"]
    rfm["monetary"] = rfm["total_merchandise_spend"]

    # Documented quartile scoring for R & M; custom F buckets because 97% have F=1
    rfm["r_score"] = pd.qcut(rfm["recency_days"], q=4, labels=[4, 3, 2, 1]).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"), q=4, labels=[1, 2, 3, 4]).astype(int)
    rfm["f_score"] = np.select(
        [
            (rfm["frequency"] >= 3) & (rfm["is_true_multiday_repeat"]),
            (rfm["frequency"] == 2) & (rfm["is_true_multiday_repeat"]),
            (rfm["frequency"] >= 2) & (~rfm["is_true_multiday_repeat"]),
        ],
        [4, 3, 2],
        default=1,
    )

    # Clear, interview-defensible business segments (historical behavior, NOT predictions)
    rfm["rfm_segment"] = np.select(
        [
            (rfm["f_score"] >= 3) & (rfm["m_score"] == 4),
            (rfm["f_score"] >= 3),
            (rfm["f_score"] == 2),
            (rfm["f_score"] == 1) & (rfm["m_score"] == 4) & (rfm["r_score"] >= 3),
            (rfm["f_score"] == 1) & (rfm["m_score"] == 4),
            (rfm["f_score"] == 1) & (rfm["r_score"] >= 3),
        ],
        [
            "High-Value Multi-Day Repeat",
            "Standard Multi-Day Repeat",
            "Sub-24h Repeat (Possible Split)",
            "One-Time High-Value Recent",
            "One-Time High-Value Older",
            "One-Time Recent (Core)",
        ],
        default="One-Time Older / Dormant",
    )

    assert len(rfm) == total_cust, f"RFM population mismatch: {len(rfm)} != {total_cust}"

    rfm_summary = (
        rfm.groupby("rfm_segment", as_index=False)
        .agg(
            customers=("customer_unique_id", "size"),
            merchandise_revenue=("monetary", "sum"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
        )
        .sort_values("merchandise_revenue", ascending=False)
        .reset_index(drop=True)
    )
    rfm_summary["customer_share_pct"] = (rfm_summary["customers"] / len(rfm) * 100).round(2)
    rfm_summary["revenue_share_pct"] = (rfm_summary["merchandise_revenue"] / rfm["monetary"].sum() * 100).round(2)
    rfm_summary["avg_recency_days"] = rfm_summary["avg_recency_days"].round(1)
    rfm_summary["avg_frequency"] = rfm_summary["avg_frequency"].round(2)
    rfm_summary["avg_monetary"] = rfm_summary["avg_monetary"].round(2)

    # Customer revenue quantiles
    qs = [0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99]
    q_df = pd.DataFrame(
        {
            "percentile": [f"P{int(q*100)}" for q in qs] + ["Mean", "Max"],
            "merchandise_spend_brl": [round(float(cust["total_merchandise_spend"].quantile(q)), 2) for q in qs]
            + [round(float(cust["total_merchandise_spend"].mean()), 2), round(float(cust["total_merchandise_spend"].max()), 2)],
        }
    )

    # Save tables
    save_table(retention_summary, "02_retention_summary.csv")
    save_table(freq_df, "02_frequency_distribution.csv")
    save_table(cohort_export, "02_cohort_retention_matrix.csv")
    save_table(gap_summary, "02_repeat_intervals_summary.csv")
    save_table(rfm_summary, "02_rfm_segments.csv")
    save_table(q_df, "02_customer_revenue_quantiles.csv")

    # --- CHART 6: Purchase Frequency Distribution ---
    fig, ax = plt.subplots(figsize=(9.5, 4.9))
    bars = ax.bar(freq_df["freq_bucket"], freq_df["customers"],
                  color=[PALETTE["primary"]] + [PALETTE["accent"]] * (len(freq_df) - 1), width=0.6)
    for b, cnt, pct in zip(bars, freq_df["customers"], freq_df["customer_share_pct"]):
        ax.text(b.get_x() + b.get_width() / 2, cnt + total_cust * 0.015,
                f"{cnt:,}\n({pct:.2f}%)", ha="center", va="bottom", fontsize=8.5, color=PALETTE["text"])
    ax.set_ylim(0, freq_df["customers"].max() * 1.18)
    ax.yaxis.set_major_formatter(lambda v, p: f"{v:,.0f}")
    ax.set_ylabel("Unique Customers (customer_unique_id)")
    ax.set_xlabel("Delivered Order Count per Customer")
    add_title_subtitle(
        fig, ax,
        "Customer Purchase Frequency Distribution (Delivered Orders)",
        f"97.00% buy only once | Raw repeat rate: {repeat_raw/total_cust*100:.2f}% ({repeat_raw:,}) | Multi-day >=24h: {repeat_gt24/total_cust*100:.2f}% ({repeat_gt24:,})",
    )
    save_chart(fig, "06_purchase_frequency_distribution.png")

    # --- CHART 7: Cohort Retention Heatmap (M1-M6 for readability!) ---
    heat_df = cohort_pivot.drop(columns=["M0"]).copy()
    heat_df.index = [f"{ym} (n={cohort_sizes[ym]:,})" for ym in heat_df.index]
    fig, ax = plt.subplots(figsize=(10.5, 6.8))
    sns.heatmap(
        heat_df,
        annot=True,
        fmt=".2f",
        cmap="YlGnBu",
        vmin=0.0,
        vmax=0.80,
        linewidths=0.5,
        linecolor="white",
        cbar_kws={"label": "Active Cohort Retention (%)"},
        ax=ax,
    )
    ax.set_xlabel("Months Since First Delivered Purchase (M0 = 100% omitted so M1–M6 variation is visible)")
    ax.set_ylabel("Acquisition Cohort")
    add_title_subtitle(
        fig, ax,
        "Monthly Cohort Retention Matrix — Months 1 to 6 (%)",
        "Delivered orders | Cohorts 2017-01 to 2018-02 (all have >=6 observable months) | Consistently below 0.75% in M1–M6",
    )
    save_chart(fig, "07_cohort_retention_heatmap.png")

    # --- CHART 8: RFM Segment Distribution (Customers % vs Revenue %) ---
    rfm_plot = rfm_summary.iloc[::-1].copy()
    y = np.arange(len(rfm_plot))
    h = 0.36
    fig, ax = plt.subplots(figsize=(10.8, 5.8))
    b1 = ax.barh(y + h / 2, rfm_plot["customer_share_pct"], height=h, color=PALETTE["secondary"], label="% of Customers")
    b2 = ax.barh(y - h / 2, rfm_plot["revenue_share_pct"], height=h, color=PALETTE["primary"], label="% of Merchandise Revenue")
    for bar, val in zip(b1, rfm_plot["customer_share_pct"]):
        ax.text(val + 0.5, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontsize=8)
    for bar, val in zip(b2, rfm_plot["revenue_share_pct"]):
        ax.text(val + 0.5, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontsize=8)
    ax.set_yticks(y)
    ax.set_yticklabels(rfm_plot["rfm_segment"])
    ax.set_xlim(0, max(rfm_plot["customer_share_pct"].max(), rfm_plot["revenue_share_pct"].max()) * 1.22)
    ax.set_xlabel("Share of Total (%)")
    ax.legend(loc="lower right")
    add_title_subtitle(
        fig, ax,
        "Historical RFM Customer Segments: Customer Share vs. Revenue Share",
        f"Observation date: {RFM_OBSERVATION_DATE.date()} | Custom F-buckets used because 97% of buyers have F=1 (not predictive LTV)",
    )
    save_chart(fig, "08_rfm_segment_distribution.png")

    # --- CHART 9: Repeat Purchase Interval Distribution ---
    fig, ax = plt.subplots(figsize=(9.8, 4.9))
    g_colors = [PALETTE["accent"] if b == "< 24 hours" else PALETTE["primary"] for b in gap_summary["gap_bucket"]]
    bars = ax.bar(gap_summary["gap_bucket"], gap_summary["gap_count"], color=g_colors, width=0.64)
    for b, cnt, pct in zip(bars, gap_summary["gap_count"], gap_summary["share_pct"]):
        ax.text(b.get_x() + b.get_width() / 2, cnt + gap_summary["gap_count"].max() * 0.02,
                f"{cnt:,}\n({pct:.1f}%)", ha="center", va="bottom", fontsize=8.3)
    ax.set_ylim(0, gap_summary["gap_count"].max() * 1.20)
    ax.set_ylabel("Consecutive Repeat-Order Gaps (Count)")
    ax.set_xlabel("Time Between Consecutive Delivered Orders (Amber = <24h, may include split checkouts)")
    add_title_subtitle(
        fig, ax,
        "Time Between Consecutive Repeat Delivered Orders",
        f"n = {len(gaps):,} repeat gaps | 29.6% occur within <24h | Median gap: {median_all_gap:.1f}d (all) vs. {median_gt24_gap:.1f}d (>=24h)",
    )
    save_chart(fig, "09_repeat_purchase_intervals.png")

    # --- CHART 10: Customer Revenue Distribution (Log X-axis for right-skew) ---
    fig, ax = plt.subplots(figsize=(10.2, 4.9))
    log_spend = np.log10(cust["total_merchandise_spend"].clip(lower=1.0))
    ax.hist(log_spend, bins=45, color=PALETTE["secondary"], edgecolor="white", linewidth=0.4)
    p50 = cust["total_merchandise_spend"].median()
    p90 = cust["total_merchandise_spend"].quantile(0.90)
    p99 = cust["total_merchandise_spend"].quantile(0.99)
    for val, label, col in [(p50, f"Median: R$ {p50:.0f}", PALETTE["primary"]),
                            (p90, f"P90: R$ {p90:.0f}", PALETTE["accent"]),
                            (p99, f"P99: R$ {p99:.0f}", PALETTE["danger"])]:
        ax.axvline(np.log10(val), color=col, linestyle="--", linewidth=1.8, label=label)
    ticks = [1, 10, 50, 100, 250, 500, 1000, 2500, 5000, 10000]
    ax.set_xticks([np.log10(t) for t in ticks])
    ax.set_xticklabels([f"R$ {t:,}" for t in ticks], rotation=30, ha="right")
    ax.yaxis.set_major_formatter(lambda v, p: f"{v:,.0f}")
    ax.set_xlabel("Cumulative Merchandise Spend per Customer (R$, log scale)")
    ax.set_ylabel("Number of Customers")
    ax.legend(loc="upper right")
    add_title_subtitle(
        fig, ax,
        "Distribution of Cumulative Customer Merchandise Spend",
        f"Heavily right-skewed | Mean: R$ {cust['total_merchandise_spend'].mean():.2f} vs. Median: R$ {p50:.2f} | Max: R$ {cust['total_merchandise_spend'].max():,.0f}",
    )
    save_chart(fig, "10_customer_revenue_distribution.png")

    return {
        "total_customers": total_cust,
        "repeat_raw": repeat_raw,
        "repeat_raw_pct": round(repeat_raw / total_cust * 100, 2),
        "repeat_gt24": repeat_gt24,
        "repeat_gt24_pct": round(repeat_gt24 / total_cust * 100, 2),
        "sub24_only": sub24_only,
        "median_gap_days": round(median_all_gap, 1),
        "median_gap_gt24_days": round(median_gt24_gap, 1),
    }


if __name__ == "__main__":
    run()
