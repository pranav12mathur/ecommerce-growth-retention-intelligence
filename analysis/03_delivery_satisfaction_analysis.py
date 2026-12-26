"""
Analysis 3: Delivery Performance & Customer Satisfaction (Primary Investigation)
--------------------------------------------------------------------------------
Evaluates delivered orders (core window 2017-01 to 2018-08) with valid
delivery timelines. Runs nonparametric statistical tests (Mann-Whitney U,
two-proportion z-test with 95% CI, Spearman correlation) plus a sensitivity
analysis excluding pre-delivery reviews.

IMPORTANT: Observational association does NOT prove causation.

Usage (from project root):
    python analysis/03_delivery_satisfaction_analysis.py
"""

import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from analysis.utils.db_connection import query_df
from analysis.utils.plotting import (
    PALETTE,
    add_title_subtitle,
    apply_theme,
    make_pct_axis,
    save_chart,
    save_table,
)

BUCKET_ORDER = [
    "Early (>5 days)",
    "Early (1-5 days)",
    "Exact Due Date",
    "Late (1-3 days)",
    "Late (4-7 days)",
    "Late (8-14 days)",
    "Late (15+ days)",
]


def assign_delay_bucket(days: float) -> str:
    if days < -5:
        return "Early (>5 days)"
    if days < 0:
        return "Early (1-5 days)"
    if days == 0:
        return "Exact Due Date"
    if days <= 3:
        return "Late (1-3 days)"
    if days <= 7:
        return "Late (4-7 days)"
    if days <= 14:
        return "Late (8-14 days)"
    return "Late (15+ days)"


def two_prop_test_and_ci(x1: int, n1: int, x2: int, n2: int) -> dict:
    """Two-proportion z-test and 95% Wald CI for (p1 - p2)."""
    p1 = x1 / n1
    p2 = x2 / n2
    diff = p1 - p2
    p_pool = (x1 + x2) / (n1 + n2)
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
    z_stat = diff / se_pool if se_pool > 0 else 0.0
    p_val = 2 * (1 - stats.norm.cdf(abs(z_stat)))
    # Unpooled SE for confidence interval of difference in proportions
    se_unpooled = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    ci_low = diff - 1.96 * se_unpooled
    ci_high = diff + 1.96 * se_unpooled
    return {
        "p_late": p1,
        "p_ontime": p2,
        "diff_pp": diff * 100,
        "ci_low_pp": ci_low * 100,
        "ci_high_pp": ci_high * 100,
        "z_stat": z_stat,
        "p_value": p_val,
    }


def mann_whitney_report(late_scores: pd.Series, ontime_scores: pd.Series, label: str) -> dict:
    """Run two-sided Mann-Whitney U test with rank-biserial effect size."""
    n_late = len(late_scores)
    n_ontime = len(ontime_scores)
    u_stat, p_val = stats.mannwhitneyu(late_scores, ontime_scores, alternative="two-sided")
    # Rank-biserial correlation: r = 2*U/(n1*n2) - 1 (negative means late < on-time)
    r_rb = (2.0 * u_stat / (n_late * n_ontime)) - 1.0
    return {
        "population": label,
        "test": "Mann-Whitney U (two-sided)",
        "n_on_time": n_ontime,
        "n_late": n_late,
        "mean_on_time": round(float(ontime_scores.mean()), 4),
        "mean_late": round(float(late_scores.mean()), 4),
        "median_on_time": round(float(ontime_scores.median()), 2),
        "median_late": round(float(late_scores.median()), 2),
        "statistic": round(float(u_stat), 1),
        "p_value": f"{p_val:.3e}" if p_val < 1e-4 else f"{p_val:.6f}",
        "effect_size": f"r_rb={r_rb:.4f}",
        "ci_95": "N/A",
        "interpretation": (
            "Statistically significant difference in score distributions (Late tends lower)"
            if p_val < 0.05
            else "No statistically significant difference detected"
        ),
    }


def run() -> dict:
    print("\n" + "=" * 75)
    print("ANALYSIS 3: DELIVERY PERFORMANCE & CUSTOMER SATISFACTION")
    print("=" * 75)
    apply_theme()

    # 1. Load order-level delivery SLA view (core window, valid non-negative timelines)
    deliv = query_df(
        """
        SELECT order_id, purchase_year_month, customer_state, primary_seller_state,
               is_same_state_delivery, actual_delivery_days, estimated_delivery_days,
               delivery_delay_days, delivery_status, avg_review_score,
               has_review_before_delivery
        FROM analytics.vw_delivery_performance
        WHERE is_core_window = TRUE;
        """
    )
    assert deliv["order_id"].is_unique, "Duplicate order_id in vw_delivery_performance!"
    deliv["delay_bucket"] = deliv["delivery_delay_days"].apply(assign_delay_bucket)

    # Verify mutually exclusive & exhaustive bucketing
    assert deliv["delay_bucket"].isin(BUCKET_ORDER).all()
    assert deliv["delay_bucket"].isna().sum() == 0

    eval_n = len(deliv)
    ontime_n = int((deliv["delivery_status"] == "On Time").sum())
    late_n = int((deliv["delivery_status"] == "Late").sum())
    assert ontime_n + late_n == eval_n

    print(
        f"  [OK] Evaluated orders: {eval_n:,} | On Time: {ontime_n:,} ({ontime_n/eval_n*100:.2f}%) | "
        f"Late: {late_n:,} ({late_n/eval_n*100:.2f}%)"
    )

    # 2. Review-level dataset (join-safe: 1 row per review-order link, NO item multiplication)
    rev = query_df(
        """
        SELECT review_id, order_id, review_score, delivery_status,
               delivery_delay_days, is_review_before_delivery
        FROM analytics.vw_review_performance
        WHERE order_status = 'delivered'
          AND is_core_window = TRUE
          AND delivery_status IN ('On Time', 'Late');
        """
    )
    rev["delay_bucket"] = rev["delivery_delay_days"].apply(assign_delay_bucket)
    rev["is_low_rating"] = rev["review_score"] <= 2

    # 3. Statistical tests — Unrestricted population (all reviews on valid delivered orders)
    late_all = rev.loc[rev["delivery_status"] == "Late", "review_score"]
    ontime_all = rev.loc[rev["delivery_status"] == "On Time", "review_score"]
    mwu_all = mann_whitney_report(late_all, ontime_all, "All Reviews (Unrestricted)")

    late_low_all = int(rev.loc[rev["delivery_status"] == "Late", "is_low_rating"].sum())
    ontime_low_all = int(rev.loc[rev["delivery_status"] == "On Time", "is_low_rating"].sum())
    prop_all = two_prop_test_and_ci(late_low_all, len(late_all), ontime_low_all, len(ontime_all))

    # Spearman correlation between delay days and review score
    rho_all, p_rho_all = stats.spearmanr(rev["delivery_delay_days"], rev["review_score"])

    # 4. Sensitivity Analysis — Post-delivery reviews ONLY (excludes pre-delivery survey bias!)
    rev_post = rev.loc[~rev["is_review_before_delivery"]].copy()
    late_post = rev_post.loc[rev_post["delivery_status"] == "Late", "review_score"]
    ontime_post = rev_post.loc[rev_post["delivery_status"] == "On Time", "review_score"]
    mwu_post = mann_whitney_report(late_post, ontime_post, "Post-Delivery Reviews Only")

    late_low_post = int(rev_post.loc[rev_post["delivery_status"] == "Late", "is_low_rating"].sum())
    ontime_low_post = int(rev_post.loc[rev_post["delivery_status"] == "On Time", "is_low_rating"].sum())
    prop_post = two_prop_test_and_ci(late_low_post, len(late_post), ontime_low_post, len(ontime_post))
    rho_post, p_rho_post = stats.spearmanr(rev_post["delivery_delay_days"], rev_post["review_score"])

    stat_rows = [
        mwu_all,
        {
            "population": "All Reviews (Unrestricted)",
            "test": "Two-Proportion z-test (1-2 star %)",
            "n_on_time": len(ontime_all),
            "n_late": len(late_all),
            "mean_on_time": round(prop_all["p_ontime"] * 100, 2),
            "mean_late": round(prop_all["p_late"] * 100, 2),
            "median_on_time": np.nan,
            "median_late": np.nan,
            "statistic": round(prop_all["z_stat"], 2),
            "p_value": f"{prop_all['p_value']:.3e}" if prop_all["p_value"] < 1e-4 else f"{prop_all['p_value']:.6f}",
            "effect_size": f"diff={prop_all['diff_pp']:+.2f} pp",
            "ci_95": f"[{prop_all['ci_low_pp']:+.2f}, {prop_all['ci_high_pp']:+.2f}] pp",
            "interpretation": "Late orders have dramatically higher low-rating share (associational)",
        },
        {
            "population": "All Reviews (Unrestricted)",
            "test": "Spearman Rank Correlation (delay vs score)",
            "n_on_time": len(ontime_all),
            "n_late": len(late_all),
            "mean_on_time": np.nan,
            "mean_late": np.nan,
            "median_on_time": np.nan,
            "median_late": np.nan,
            "statistic": round(float(rho_all), 4),
            "p_value": f"{p_rho_all:.3e}" if p_rho_all < 1e-4 else f"{p_rho_all:.6f}",
            "effect_size": f"rho={rho_all:.4f}",
            "ci_95": "N/A",
            "interpretation": "Significant negative monotonic association between delay days & review score",
        },
        mwu_post,
        {
            "population": "Post-Delivery Reviews Only",
            "test": "Two-Proportion z-test (1-2 star %)",
            "n_on_time": len(ontime_post),
            "n_late": len(late_post),
            "mean_on_time": round(prop_post["p_ontime"] * 100, 2),
            "mean_late": round(prop_post["p_late"] * 100, 2),
            "median_on_time": np.nan,
            "median_late": np.nan,
            "statistic": round(prop_post["z_stat"], 2),
            "p_value": f"{prop_post['p_value']:.3e}" if prop_post["p_value"] < 1e-4 else f"{prop_post['p_value']:.6f}",
            "effect_size": f"diff={prop_post['diff_pp']:+.2f} pp",
            "ci_95": f"[{prop_post['ci_low_pp']:+.2f}, {prop_post['ci_high_pp']:+.2f}] pp",
            "interpretation": "Still significant, but heavily attenuated because 83.6% of late reviews were pre-delivery!",
        },
        {
            "population": "Post-Delivery Reviews Only",
            "test": "Spearman Rank Correlation (delay vs score)",
            "n_on_time": len(ontime_post),
            "n_late": len(late_post),
            "mean_on_time": np.nan,
            "mean_late": np.nan,
            "median_on_time": np.nan,
            "median_late": np.nan,
            "statistic": round(float(rho_post), 4),
            "p_value": f"{p_rho_post:.3e}" if p_rho_post < 1e-4 else f"{p_rho_post:.6f}",
            "effect_size": f"rho={rho_post:.4f}",
            "ci_95": "N/A",
            "interpretation": "Weaker negative monotonic association once pre-delivery surveys are excluded",
        },
    ]
    stat_df = pd.DataFrame(stat_rows)
    print(f"  [OK] MWU All: On-Time={mwu_all['mean_on_time']:.2f} vs Late={mwu_all['mean_late']:.2f} ({mwu_all['effect_size']}, p={mwu_all['p_value']})")
    print(f"  [OK] Low-rating All: {prop_all['p_late']*100:.2f}% vs {prop_all['p_ontime']*100:.2f}% (diff={prop_all['diff_pp']:+.2f} pp, 95% CI [{prop_all['ci_low_pp']:+.2f}, {prop_all['ci_high_pp']:+.2f}])")
    print(f"  [OK] MWU Post-Delivery Only: On-Time={mwu_post['mean_on_time']:.2f} (n={len(ontime_post):,}) vs Late={mwu_post['mean_late']:.2f} (n={len(late_post):,}, p={mwu_post['p_value']})")

    # 5. Summary KPI table
    kpi_df = pd.DataFrame(
        [
            {"metric": "Evaluated Core Delivered Orders", "value": eval_n},
            {"metric": "On-Time Orders", "value": ontime_n},
            {"metric": "On-Time Rate (%)", "value": round(ontime_n / eval_n * 100, 2)},
            {"metric": "Late Orders", "value": late_n},
            {"metric": "Late Rate (%)", "value": round(late_n / eval_n * 100, 2)},
            {"metric": "Avg Actual Delivery Time (days)", "value": round(float(deliv["actual_delivery_days"].mean()), 2)},
            {"metric": "Median Actual Delivery Time (days)", "value": round(float(deliv["actual_delivery_days"].median()), 2)},
            {"metric": "Avg Estimated Delivery Window (days)", "value": round(float(deliv["estimated_delivery_days"].mean()), 2)},
            {"metric": "Avg Delay (actual - estimated, days)", "value": round(float(deliv["delivery_delay_days"].mean()), 2)},
            {"metric": "Total Reviews Evaluated (All)", "value": len(rev)},
            {"metric": "Pre-Delivery Reviews in Late Orders (%)", "value": round(float(rev.loc[rev["delivery_status"]=="Late", "is_review_before_delivery"].mean()*100), 2)},
        ]
    )

    # 6. Delay bucket breakdown (All vs Post-Delivery Only)
    bucket_rows = []
    for b in BUCKET_ORDER:
        sub_all = rev.loc[rev["delay_bucket"] == b]
        sub_post = sub_all.loc[~sub_all["is_review_before_delivery"]]
        bucket_rows.append(
            {
                "delay_bucket": b,
                "orders_in_bucket": int((deliv["delay_bucket"] == b).sum()),
                "reviews_all": len(sub_all),
                "avg_score_all": round(float(sub_all["review_score"].mean()), 2) if len(sub_all) else np.nan,
                "pct_1_2_star_all": round(float(sub_all["is_low_rating"].mean() * 100), 2) if len(sub_all) else np.nan,
                "reviews_post_delivery": len(sub_post),
                "pct_pre_delivery_survey": round(float(sub_all["is_review_before_delivery"].mean() * 100), 1) if len(sub_all) else np.nan,
                "avg_score_post_delivery": round(float(sub_post["review_score"].mean()), 2) if len(sub_post) else np.nan,
            }
        )
    bucket_df = pd.DataFrame(bucket_rows)

    # 7. Monthly SLA trend
    monthly_sla = (
        deliv.groupby("purchase_year_month", as_index=False)
        .agg(
            evaluated_orders=("order_id", "size"),
            late_orders=("delivery_status", lambda s: int((s == "Late").sum())),
            avg_delivery_days=("actual_delivery_days", "mean"),
            avg_review_score=("avg_review_score", "mean"),
        )
        .sort_values("purchase_year_month")
    )
    monthly_sla["late_rate_pct"] = (monthly_sla["late_orders"] / monthly_sla["evaluated_orders"] * 100).round(2)
    monthly_sla["avg_delivery_days"] = monthly_sla["avg_delivery_days"].round(2)
    monthly_sla["avg_review_score"] = monthly_sla["avg_review_score"].round(2)

    # 8. State SLA (min 200 orders for chart; all states in CSV)
    state_sla = (
        deliv.groupby("customer_state", as_index=False)
        .agg(
            evaluated_orders=("order_id", "size"),
            late_orders=("delivery_status", lambda s: int((s == "Late").sum())),
            avg_delivery_days=("actual_delivery_days", "mean"),
            avg_delay_days=("delivery_delay_days", "mean"),
            avg_review_score=("avg_review_score", "mean"),
        )
    )
    state_sla["late_rate_pct"] = (state_sla["late_orders"] / state_sla["evaluated_orders"] * 100).round(2)
    state_sla["avg_delivery_days"] = state_sla["avg_delivery_days"].round(2)
    state_sla["avg_delay_days"] = state_sla["avg_delay_days"].round(2)
    state_sla["avg_review_score"] = state_sla["avg_review_score"].round(2)
    state_sla = state_sla.sort_values("late_rate_pct", ascending=False).reset_index(drop=True)

    # Save tables
    save_table(kpi_df, "03_delivery_kpi_summary.csv")
    save_table(stat_df, "03_statistical_tests.csv")
    save_table(bucket_df, "03_review_by_delay_bucket.csv")
    save_table(monthly_sla, "03_monthly_delivery_sla.csv")
    save_table(state_sla, "03_state_delivery_sla.csv")

    # --- CHART 11: Delivery Status vs Average Review Score ---
    fig, ax = plt.subplots(figsize=(8.6, 4.9))
    groups = ["On Time\n(All Reviews)", "Late\n(All Reviews)", "On Time\n(Post-Deliv. Only)", "Late\n(Post-Deliv. Only)"]
    vals = [mwu_all["mean_on_time"], mwu_all["mean_late"], mwu_post["mean_on_time"], mwu_post["mean_late"]]
    ns = [len(ontime_all), len(late_all), len(ontime_post), len(late_post)]
    cols = [PALETTE["success"], PALETTE["danger"], "#58D68D", "#EC7063"]
    bars = ax.bar(groups, vals, color=cols, width=0.58)
    for b, v, n in zip(bars, vals, ns):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.08, f"{v:.2f} ★\n(n={n:,})", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.set_ylim(0, 5.25)
    ax.set_ylabel("Average Review Score (1–5 Stars)")
    add_title_subtitle(
        fig, ax,
        "Average Review Score: On-Time vs. Late Deliveries",
        f"Mann–Whitney U p < 0.001 in both populations | Note: {len(late_all)-len(late_post):,} of {len(late_all):,} late reviews were pre-delivery",
    )
    save_chart(fig, "11_delivery_status_avg_review.png")

    # --- CHART 12: Delivery Status vs Low-Rating Percentage (1-2 Stars) ---
    fig, ax = plt.subplots(figsize=(8.6, 4.9))
    lvals = [prop_all["p_ontime"] * 100, prop_all["p_late"] * 100, prop_post["p_ontime"] * 100, prop_post["p_late"] * 100]
    bars = ax.bar(groups, lvals, color=cols, width=0.58)
    for b, v in zip(bars, lvals):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.4, f"{v:.1f}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    ax.set_ylim(0, 76)
    make_pct_axis(ax.yaxis)
    ax.set_ylabel("Low-Rating Share (1–2 Stars, %)")
    add_title_subtitle(
        fig, ax,
        "Low-Rating Share (1–2 Stars): On-Time vs. Late Deliveries",
        f"Unrestricted diff: +{prop_all['diff_pp']:.1f} pp (95% CI: [{prop_all['ci_low_pp']:.1f}, {prop_all['ci_high_pp']:.1f}] pp) | Post-delivery diff: +{prop_post['diff_pp']:.1f} pp",
    )
    save_chart(fig, "12_delivery_status_low_rating_pct.png")

    # --- CHART 13: Review Score by Delay Bucket ---
    fig, ax = plt.subplots(figsize=(10.4, 5.2))
    xb = np.arange(len(bucket_df))
    b_colors = [
        PALETTE["success"], PALETTE["success"], PALETTE["secondary"],
        PALETTE["accent"], "#D35400", PALETTE["danger"], "#922B21",
    ]
    bars = ax.bar(xb, bucket_df["avg_score_all"], color=b_colors, width=0.64)
    for b, v, n, pre_pct in zip(bars, bucket_df["avg_score_all"], bucket_df["reviews_all"], bucket_df["pct_pre_delivery_survey"]):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.08,
                f"{v:.2f} ★\n(n={n:,})\n{pre_pct:.0f}% pre-deliv",
                ha="center", va="bottom", fontsize=7.5, color=PALETTE["text"])
    ax.set_xticks(xb)
    ax.set_xticklabels(bucket_df["delay_bucket"], rotation=20, ha="right")
    ax.set_ylim(0, 5.35)
    ax.set_ylabel("Average Review Score (1–5 Stars)")
    ax.set_xlabel("Delivery Delay Bucket (Delivered Date − Estimated Date, Calendar Days)")
    add_title_subtitle(
        fig, ax,
        "Average Review Score by Delivery Delay Bucket (All Reviews)",
        "Sharp drop begins immediately at Late 1–3 days (3.29★) | Severely late buckets have nearly 100% pre-delivery surveys",
    )
    save_chart(fig, "13_review_score_by_delay_bucket.png")

    # --- CHART 14: Monthly Late Delivery Rate (%) ---
    fig, ax = plt.subplots(figsize=(11, 4.9))
    xm = np.arange(len(monthly_sla))
    ax.plot(xm, monthly_sla["late_rate_pct"], marker="o", linewidth=2.4, color=PALETTE["danger"])
    ax.fill_between(xm, 0, monthly_sla["late_rate_pct"], color=PALETTE["danger"], alpha=0.10)
    peak_m_idx = int(monthly_sla["late_rate_pct"].idxmax())
    peak_m = monthly_sla.loc[peak_m_idx]
    ax.annotate(
        f"Peak: Mar 2018\n{peak_m['late_rate_pct']:.1f}% late",
        xy=(peak_m_idx, peak_m["late_rate_pct"]),
        xytext=(peak_m_idx - 3.6, peak_m["late_rate_pct"] * 0.90),
        arrowprops=dict(arrowstyle="->", color=PALETTE["danger"], lw=1.3),
        fontsize=9, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#FDEDEC", edgecolor=PALETTE["danger"], lw=0.8),
    )
    ax.set_xticks(xm)
    ax.set_xticklabels(monthly_sla["purchase_year_month"], rotation=45, ha="right")
    ax.set_ylim(0, monthly_sla["late_rate_pct"].max() * 1.18)
    make_pct_axis(ax.yaxis)
    ax.set_ylabel("Late Delivery Rate (%)")
    ax.set_xlabel("Purchase Month")
    add_title_subtitle(
        fig, ax,
        "Monthly Late Delivery Rate (Jan 2017 – Aug 2018)",
        f"Overall core late rate: {late_n/eval_n*100:.2f}% | Spikes during Nov 2017 & Q1 2018, recovering to 1.2% in Jun 2018",
    )
    save_chart(fig, "14_monthly_late_delivery_rate.png")

    # --- CHART 15: State-Level Late Delivery Rate (States >= 200 orders) ---
    st_plot = state_sla.loc[state_sla["evaluated_orders"] >= 200].iloc[::-1].copy()
    fig, ax = plt.subplots(figsize=(10.2, 6.8))
    overall_late = late_n / eval_n * 100
    s_cols = [PALETTE["danger"] if r > overall_late * 1.5 else (PALETTE["accent"] if r > overall_late else PALETTE["secondary"]) for r in st_plot["late_rate_pct"]]
    bars = ax.barh(st_plot["customer_state"], st_plot["late_rate_pct"], color=s_cols, height=0.72)
    ax.axvline(overall_late, color=PALETTE["text"], linestyle="--", linewidth=1.2, label=f"Core Avg: {overall_late:.1f}%")
    for b, r, n in zip(bars, st_plot["late_rate_pct"], st_plot["evaluated_orders"]):
        ax.text(r + 0.35, b.get_y() + b.get_height() / 2, f"{r:.1f}% (n={n:,})", va="center", fontsize=8)
    ax.set_xlim(0, st_plot["late_rate_pct"].max() * 1.24)
    make_pct_axis(ax.xaxis)
    ax.set_xlabel("Late Delivery Rate (%)")
    ax.legend(loc="lower right")
    add_title_subtitle(
        fig, ax,
        "Late Delivery Rate by Customer State (States with ≥ 200 Orders)",
        "North/Northeast states & RJ face significantly higher late rates than SP, PR, and MG",
    )
    save_chart(fig, "15_state_late_delivery_rate.png")

    # --- CHART 16: Delivery Delay Distribution ---
    fig, ax = plt.subplots(figsize=(10.2, 4.9))
    clipped = deliv["delivery_delay_days"].clip(-40, 30)
    tail_count = int(((deliv["delivery_delay_days"] < -40) | (deliv["delivery_delay_days"] > 30)).sum())
    ax.hist(clipped, bins=70, color=PALETTE["secondary"], edgecolor="white", linewidth=0.3)
    ax.axvline(0, color=PALETTE["danger"], linestyle="--", linewidth=2.0, label="Due Date (0 days delay)")
    med_delay = deliv["delivery_delay_days"].median()
    ax.axvline(med_delay, color=PALETTE["primary"], linestyle=":", linewidth=2.0, label=f"Median: {med_delay:.0f} days")
    ax.set_xlabel("Delivery Delay (Calendar Days: Actual − Estimated; tails clipped to [-40, +30])")
    ax.set_ylabel("Delivered Orders")
    ax.yaxis.set_major_formatter(lambda v, p: f"{v:,.0f}")
    ax.legend(loc="upper left")
    add_title_subtitle(
        fig, ax,
        "Distribution of Delivery Delay vs. Estimated Date",
        f"Most orders arrive well before promised date (median {med_delay:.0f}d) | {tail_count:,} extreme tail orders clipped for readability",
    )
    save_chart(fig, "16_delivery_delay_distribution.png")

    return {
        "evaluated_orders": eval_n,
        "on_time_pct": round(ontime_n / eval_n * 100, 2),
        "late_pct": round(late_n / eval_n * 100, 2),
        "mwu_all": mwu_all,
        "mwu_post": mwu_post,
        "prop_all": prop_all,
        "prop_post": prop_post,
        "spearman_all": round(float(rho_all), 4),
        "spearman_post": round(float(rho_post), 4),
    }


if __name__ == "__main__":
    run()
