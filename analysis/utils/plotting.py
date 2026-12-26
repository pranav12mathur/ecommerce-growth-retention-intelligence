"""
Shared Matplotlib / Seaborn styling utility for consistent, publication-grade charts.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
CHARTS_DIR = ROOT_DIR / "analysis" / "outputs" / "charts"
TABLES_DIR = ROOT_DIR / "analysis" / "outputs" / "tables"

# Consistent corporate color palette (colorblind-friendly, high contrast)
PALETTE = {
    "primary": "#1B4F72",      # Deep Navy Blue
    "secondary": "#2E86AB",    # Steel Blue
    "accent": "#E67E22",       # Warm Amber (alerts / late / highlights)
    "danger": "#C0392B",       # Muted Crimson (severe negative / late)
    "success": "#27AE60",      # Balanced Green (on-time / positive growth)
    "neutral": "#7F8C8D",      # Slate Gray
    "light_bg": "#F8FAFC",
    "grid": "#E2E8F0",
    "text": "#1E293B",
}


def apply_theme() -> None:
    """Apply clean, minimal, GitHub-ready styling across all charts."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
            "axes.titlecolor": PALETTE["text"],
            "axes.labelcolor": PALETTE["text"],
            "axes.spines.top": False,
            "axes.spines.right": False,
            "grid.color": PALETTE["grid"],
            "grid.linewidth": 0.7,
            "xtick.color": "#334155",
            "ytick.color": "#334155",
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 13,
            "axes.labelsize": 10.5,
            "legend.frameon": True,
            "legend.facecolor": "white",
            "legend.edgecolor": "#E2E8F0",
            "savefig.dpi": 240,
        }
    )


def add_title_subtitle(fig, ax, title: str, subtitle: str) -> None:
    """Add a clean left-aligned title and muted subtitle above the axes."""
    fig.text(
        0.06,
        0.96,
        title,
        fontsize=14,
        fontweight="bold",
        color=PALETTE["text"],
        ha="left",
        va="top",
    )
    fig.text(
        0.06,
        0.915,
        subtitle,
        fontsize=10,
        color="#475569",
        ha="left",
        va="top",
    )


def brl_formatter(x, _pos) -> str:
    """Format currency ticks concisely in Brazilian Reais (R$)."""
    if abs(x) >= 1_000_000:
        return f"R$ {x/1_000_000:.2f}M"
    if abs(x) >= 1_000:
        return f"R$ {x/1_000:.0f}k"
    return f"R$ {x:.0f}"


def pct_formatter(x, _pos) -> str:
    return f"{x:.0f}%"


def save_chart(fig, filename: str, rect=(0.02, 0.02, 0.98, 0.88)) -> Path:
    """Apply tight layout leaving headroom for title/subtitle and save PNG."""
    fig.tight_layout(rect=rect)
    out = CHARTS_DIR / filename
    fig.savefig(out, dpi=240, facecolor="white")
    plt.close(fig)
    print(f"  [Chart] {out.relative_to(ROOT_DIR)}")
    return out


def save_table(df, filename: str) -> Path:
    """Save a summary CSV table cleanly in analysis/outputs/tables/."""
    out = TABLES_DIR / filename
    df.to_csv(out, index=False, encoding="utf-8")
    print(f"  [Table] {out.relative_to(ROOT_DIR)} ({len(df):,} rows)")
    return out


def make_brl_axis(axis) -> None:
    axis.set_major_formatter(mticker.FuncFormatter(brl_formatter))


def make_pct_axis(axis) -> None:
    axis.set_major_formatter(mticker.FuncFormatter(pct_formatter))
