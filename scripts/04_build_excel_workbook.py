"""
Phase 5: Build Professional Excel Executive Analytics Workbook
--------------------------------------------------------------
Generates: excel/E-Commerce_Executive_Analytics.xlsx

Sources:
  - Verified Phase 4 summary CSV tables in analysis/outputs/tables/
  - Verified Phase 3 PostgreSQL SQL baselines (hard-checked against Phase 4)

No raw data, processed data, or PostgreSQL tables are modified.
Uses openpyxl (3.1.5). Note: openpyxl stores Excel formulas cleanly and sets
`fullCalcOnLoad = True` so Microsoft Excel recalculates all values on open.
Native Excel PivotTables are NOT authored via openpyxl (known library
limitation); formula-driven analytical summaries + real Excel Tables are used.

Usage (from project root):
    python scripts/04_build_excel_workbook.py
"""

from pathlib import Path
import pandas as pd
import openpyxl
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parent.parent
TABLES_DIR = ROOT / "analysis" / "outputs" / "tables"
EXCEL_OUT = ROOT / "excel" / "E-Commerce_Executive_Analytics.xlsx"

# --- Corporate Design Tokens ---
NAVY = "1B4F72"
STEEL = "2E86AB"
TEAL = "148F77"
AMBER = "D68910"
CRIMSON = "C0392B"
GREEN = "1E8449"
PURPLE = "6C3483"
SLATE = "2C3E50"
GRAY_DARK = "566573"
GRAY_MUTED = "95A5A6"
BG_LIGHT = "F4F6F9"
BG_INPUT = "EBF5FB"
BG_PASS = "D5F5E3"
BG_FAIL = "FADBD8"
BG_WARN = "FCF3CF"
BORDER_COLOR = "CBD5E1"
WHITE = "FFFFFF"
TEXT_DARK = "1E293B"
TEXT_MUTED = "475569"

FONT_NAME = "Calibri"
THIN_SIDE = Side(style="thin", color=BORDER_COLOR)
MED_NAVY = Side(style="medium", color=NAVY)
DOUBLE_NAVY = Side(style="double", color=NAVY)

BORDER_CELL = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
BORDER_TOTAL = Border(top=THIN_SIDE, bottom=DOUBLE_NAVY, left=THIN_SIDE, right=THIN_SIDE)
BORDER_CARD = Border(left=Side(style="thick", color=STEEL), right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

FILL_NAVY = PatternFill("solid", fgColor=NAVY)
FILL_STEEL = PatternFill("solid", fgColor=STEEL)
FILL_SUBHDR = PatternFill("solid", fgColor="E2E8F0")
FILL_LIGHT = PatternFill("solid", fgColor=BG_LIGHT)
FILL_INPUT = PatternFill("solid", fgColor=BG_INPUT)
FILL_WHITE = PatternFill("solid", fgColor=WHITE)
FILL_PASS = PatternFill("solid", fgColor=BG_PASS)
FILL_FAIL = PatternFill("solid", fgColor=BG_FAIL)
FILL_WARN = PatternFill("solid", fgColor=BG_WARN)

FMT_BRL = '"R$ "#,##0.00'
FMT_BRL_INT = '"R$ "#,##0'
FMT_INT = "#,##0"
FMT_PCT = "0.00%"
FMT_PCT1 = "0.0%"
FMT_DEC1 = "0.0"
FMT_DEC2 = "0.00"
FMT_STAR = '0.00" ★"'

# Verified SQL baselines from executed Phase 3 queries (sql/06_business_analysis.sql)
SQL_BASELINES = {
    "core_merch_rev": 13181027.13,
    "core_freight_rev": 2192092.88,
    "core_gmv": 15373120.01,
    "core_delivered_orders": 96211,
    "all_merch_rev": 13221498.11,
    "all_unique_deliv_customers": 93358,
    "raw_repeat_buyers": 2801,
    "raw_repeat_rate": 0.0300,
    "multiday_repeat_rate": 0.0213,
    "core_late_rate": 0.0679,
}


def load_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES_DIR / name)


def setup_sheet(ws, tab_color: str, hide_grid: bool = True, freeze: str | None = None, landscape: bool = True):
    ws.sheet_properties.tabColor = tab_color
    ws.views.sheetView[0].showGridLines = not hide_grid
    if freeze:
        ws.freeze_panes = freeze
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE if landscape else ws.ORIENTATION_PORTRAIT
    ws.page_setup.paperSize = ws.PAPERSIZE_LETTER
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0


def add_banner(ws, max_col: int, title: str, subtitle: str, fill_hex: str = NAVY):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    c1 = ws.cell(1, 1, title)
    c1.font = Font(name=FONT_NAME, size=16, bold=True, color=WHITE)
    c1.fill = PatternFill("solid", fgColor=fill_hex)
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    c2 = ws.cell(2, 1, subtitle)
    c2.font = Font(name=FONT_NAME, size=10, italic=True, color="E2E8F0")
    c2.fill = PatternFill("solid", fgColor=fill_hex)
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 10


def add_section_hdr(ws, row: int, start_col: int, end_col: int, text: str, color: str = STEEL):
    ws.merge_cells(start_row=row, start_column=start_col, end_row=row, end_column=end_col)
    c = ws.cell(row, start_col, text)
    c.font = Font(name=FONT_NAME, size=11, bold=True, color=WHITE)
    c.fill = PatternFill("solid", fgColor=color)
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = 22


def style_header_row(ws, row: int, start_col: int, end_col: int, fill_hex: str = NAVY):
    for col in range(start_col, end_col + 1):
        c = ws.cell(row, col)
        c.font = Font(name=FONT_NAME, size=9.5, bold=True, color=WHITE)
        c.fill = PatternFill("solid", fgColor=fill_hex)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER_CELL
    ws.row_dimensions[row].height = 28


def write_df_as_table(
    ws,
    df: pd.DataFrame,
    start_row: int,
    start_col: int,
    table_name: str,
    col_formats: dict | None = None,
    header_fill: str = NAVY,
) -> tuple[int, int]:
    """Write DataFrame with real Excel Table formatting and return (header_row, last_data_row)."""
    cols = list(df.columns)
    for j, col_name in enumerate(cols):
        cell = ws.cell(start_row, start_col + j, col_name)
        cell.font = Font(name=FONT_NAME, size=9.5, bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=header_fill)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[start_row].height = 24

    for i, row_vals in enumerate(df.itertuples(index=False, name=None), start=1):
        r = start_row + i
        for j, val in enumerate(row_vals):
            v = None if pd.isna(val) else val
            c = ws.cell(r, start_col + j, v)
            c.font = Font(name=FONT_NAME, size=9.5, color=TEXT_DARK)
            c.border = BORDER_CELL
            if col_formats and cols[j] in col_formats:
                c.number_format = col_formats[cols[j]]
            c.alignment = Alignment(vertical="center")

    last_row = start_row + len(df)
    end_col = start_col + len(cols) - 1
    ref = f"{get_column_letter(start_col)}{start_row}:{get_column_letter(end_col)}{last_row}"
    tbl = Table(displayName=table_name, ref=ref)
    tbl.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2", showFirstColumn=False, showLastColumn=False,
        showRowStripes=True, showColumnStripes=False
    )
    ws.add_table(tbl)
    return start_row, last_row


def set_col_widths(ws, widths: dict):
    for col_letter, width in widths.items():
        ws.column_dimensions[col_letter].width = width


def make_kpi_card(ws, row: int, col: int, label: str, formula: str, num_fmt: str, note: str, accent: str = STEEL):
    """Create a 2-column × 3-row executive KPI card."""
    ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=col + 1)
    ws.merge_cells(start_row=row + 1, start_column=col, end_row=row + 1, end_column=col + 1)
    ws.merge_cells(start_row=row + 2, start_column=col, end_row=row + 2, end_column=col + 1)

    thick = Side(style="thick", color=accent)
    for r_off in range(3):
        for c_off in range(2):
            cell = ws.cell(row + r_off, col + c_off)
            cell.fill = FILL_LIGHT
            cell.border = Border(
                left=thick if c_off == 0 else None,
                right=THIN_SIDE if c_off == 1 else None,
                top=THIN_SIDE if r_off == 0 else None,
                bottom=THIN_SIDE if r_off == 2 else None,
            )

    lbl = ws.cell(row, col, label)
    lbl.font = Font(name=FONT_NAME, size=8.5, bold=True, color=TEXT_MUTED)
    lbl.alignment = Alignment(horizontal="left", vertical="center", indent=1)

    val = ws.cell(row + 1, col, formula)
    val.font = Font(name=FONT_NAME, size=15, bold=True, color=NAVY)
    val.number_format = num_fmt
    val.alignment = Alignment(horizontal="left", vertical="center", indent=1)

    nt = ws.cell(row + 2, col, note)
    nt.font = Font(name=FONT_NAME, size=7.5, italic=True, color=TEXT_MUTED)
    nt.alignment = Alignment(horizontal="left", vertical="center", indent=1)


def build_workbook() -> Path:
    EXCEL_OUT.parent.mkdir(parents=True, exist_ok=True)

    # Load verified Phase 4 CSV tables
    monthly_df = load_csv("01_monthly_revenue_growth.csv")
    weekday_df = load_csv("01_seasonality_weekday.csv")
    rev_kpis_df = load_csv("01_revenue_kpis.csv")
    ret_sum_df = load_csv("02_retention_summary.csv")
    freq_df = load_csv("02_frequency_distribution.csv")
    cohort_df = load_csv("02_cohort_retention_matrix.csv")
    rfm_df = load_csv("02_rfm_segments.csv")
    gap_df = load_csv("02_repeat_intervals_summary.csv")
    quant_df = load_csv("02_customer_revenue_quantiles.csv")
    deliv_kpi_df = load_csv("03_delivery_kpi_summary.csv")
    stat_df = load_csv("03_statistical_tests.csv")
    bucket_df = load_csv("03_review_by_delay_bucket.csv")
    monthly_sla_df = load_csv("03_monthly_delivery_sla.csv")
    state_sla_df = load_csv("03_state_delivery_sla.csv")
    seller_tiers_df = load_csv("04_seller_concentration_tiers.csv")
    top20_df = load_csv("04_top20_sellers.csv")
    sellers50_df = load_csv("04_sellers_min50_orders.csv")
    cats_df = load_csv("04_category_performance.csv")
    recs_df = load_csv("05_business_recommendations.csv")

    wb = openpyxl.Workbook()
    # Set Excel automatic recalculation on open
    wb.calculation.calcMode = "auto"
    wb.calculation.fullCalcOnLoad = True

    # Create all 8 visible executive/analytical sheets + 7 supporting Data_* sheets
    ws_dash = wb.active
    ws_dash.title = "Executive Dashboard"
    ws_rev = wb.create_sheet("Revenue Analysis")
    ws_ret = wb.create_sheet("Customer Retention")
    ws_del = wb.create_sheet("Delivery Satisfaction")
    ws_sel = wb.create_sheet("Seller Category")
    ws_scn = wb.create_sheet("Scenario Model")
    ws_rec = wb.create_sheet("Reconciliation")
    ws_dic = wb.create_sheet("Data Dictionary")

    ws_dm = wb.create_sheet("Data_Monthly")
    ws_dc = wb.create_sheet("Data_Customer")
    ws_dco = wb.create_sheet("Data_Cohorts")
    ws_dd = wb.create_sheet("Data_Delivery")
    ws_ds = wb.create_sheet("Data_Sellers")
    ws_dcat = wb.create_sheet("Data_Categories")
    ws_dval = wb.create_sheet("Data_Validation")

    # =========================================================================
    # SUPPORTING DATA SHEETS (compact, clean Excel Tables)
    # =========================================================================

    # --- Data_Monthly ---
    setup_sheet(ws_dm, GRAY_MUTED, hide_grid=False, freeze="A4")
    add_banner(ws_dm, 18, "Supporting Data — Monthly Revenue & Seasonality",
               "Source: analysis/outputs/tables/01_monthly_revenue_growth.csv & 01_seasonality_weekday.csv (Core Window 2017-01 to 2018-08, delivered)", GRAY_DARK)
    write_df_as_table(
        ws_dm, monthly_df, 4, 1, "tbl_monthly",
        col_formats={
            "delivered_orders": FMT_INT, "unique_customers": FMT_INT, "items_sold": FMT_INT,
            "merchandise_revenue": FMT_BRL, "freight_revenue": FMT_BRL,
            "gross_merchandise_value": FMT_BRL, "payment_value": FMT_BRL,
            "aov_merchandise": FMT_BRL, "aov_gmv": FMT_BRL,
            "avg_review_score": FMT_DEC2, "cumulative_merch_revenue": FMT_BRL,
        },
    )
    add_section_hdr(ws_dm, 27, 1, 9, "Day-of-Week Seasonality (Core Window, Delivered)", STEEL)
    write_df_as_table(
        ws_dm, weekday_df, 28, 1, "tbl_weekday",
        col_formats={"delivered_orders": FMT_INT, "merchandise_revenue": FMT_BRL, "gmv": FMT_BRL, "aov_merchandise": FMT_BRL},
    )
    set_col_widths(ws_dm, {"A": 18, "B": 13, "C": 14, "D": 15, "E": 15, "F": 12, "G": 18, "H": 15, "I": 20, "J": 16, "K": 14, "L": 12, "M": 13, "N": 16, "O": 14, "P": 14, "Q": 20, "R": 10})

    # --- Data_Customer ---
    setup_sheet(ws_dc, GRAY_MUTED, hide_grid=False, freeze="A4")
    add_banner(ws_dc, 8, "Supporting Data — Customer Retention, Frequency, Intervals & RFM",
               "Source: Phase 4 Python outputs (02_*.csv) | Identity: customer_unique_id | All delivered history (93,358 unique buyers)", GRAY_DARK)
    write_df_as_table(ws_dc, ret_sum_df, 4, 1, "tbl_ret_summary")
    add_section_hdr(ws_dc, 16, 1, 5, "Purchase Frequency Distribution", STEEL)
    write_df_as_table(ws_dc, freq_df, 17, 1, "tbl_freq_dist", col_formats={"customers": FMT_INT, "merchandise_revenue": FMT_BRL})
    add_section_hdr(ws_dc, 24, 1, 4, "Inter-Purchase Repeat Gaps", STEEL)
    write_df_as_table(ws_dc, gap_df, 25, 1, "tbl_repeat_gaps", col_formats={"gap_count": FMT_INT, "median_days": FMT_DEC2})
    add_section_hdr(ws_dc, 33, 1, 8, "RFM Segments (Obs. Date: 2018-09-01)", STEEL)
    write_df_as_table(ws_dc, rfm_df, 34, 1, "tbl_rfm", col_formats={"customers": FMT_INT, "merchandise_revenue": FMT_BRL, "avg_monetary": FMT_BRL})
    add_section_hdr(ws_dc, 43, 1, 2, "Customer Revenue Quantiles", STEEL)
    write_df_as_table(ws_dc, quant_df, 44, 1, "tbl_cust_quant", col_formats={"merchandise_spend_brl": FMT_BRL})
    set_col_widths(ws_dc, {"A": 42, "B": 16, "C": 18, "D": 16, "E": 15, "F": 15, "G": 16, "H": 16})

    # --- Data_Cohorts ---
    setup_sheet(ws_dco, GRAY_MUTED, hide_grid=False, freeze="A4")
    add_banner(ws_dco, 9, "Supporting Data — Monthly Cohort Retention Matrix (Stored as Decimals)",
               "Source: 02_cohort_retention_matrix.csv | Values divided by 100 so Excel % formatting is exact", GRAY_DARK)
    cohort_dec = cohort_df.copy()
    for mcol in ["M0", "M1", "M2", "M3", "M4", "M5", "M6"]:
        cohort_dec[mcol] = cohort_dec[mcol] / 100.0
    write_df_as_table(
        ws_dco, cohort_dec, 4, 1, "tbl_cohorts",
        col_formats={"cohort_size": FMT_INT, "M0": FMT_PCT, "M1": FMT_PCT, "M2": FMT_PCT, "M3": FMT_PCT, "M4": FMT_PCT, "M5": FMT_PCT, "M6": FMT_PCT},
    )
    set_col_widths(ws_dco, {"A": 18, "B": 13, "C": 10, "D": 10, "E": 10, "F": 10, "G": 10, "H": 10, "I": 10})

    # --- Data_Delivery ---
    setup_sheet(ws_dd, GRAY_MUTED, hide_grid=False, freeze="A4")
    add_banner(ws_dd, 13, "Supporting Data — Delivery SLA, Statistical Tests, Buckets & States",
               "Source: Phase 4 Python outputs (03_*.csv) | Core window valid delivered orders (n=96,184)", GRAY_DARK)
    write_df_as_table(ws_dd, deliv_kpi_df, 4, 1, "tbl_deliv_kpi")
    add_section_hdr(ws_dd, 17, 1, 13, "Formal Statistical Test Results (SciPy)", STEEL)
    write_df_as_table(ws_dd, stat_df, 18, 1, "tbl_stat_tests")
    add_section_hdr(ws_dd, 26, 1, 8, "Review Score by Delay Bucket", STEEL)
    write_df_as_table(ws_dd, bucket_df, 27, 1, "tbl_delay_buckets", col_formats={"orders_in_bucket": FMT_INT, "reviews_all": FMT_INT, "reviews_post_delivery": FMT_INT})
    add_section_hdr(ws_dd, 36, 1, 6, "Monthly Late Delivery Rate", STEEL)
    write_df_as_table(ws_dd, monthly_sla_df, 37, 1, "tbl_monthly_sla", col_formats={"evaluated_orders": FMT_INT, "late_orders": FMT_INT})
    add_section_hdr(ws_dd, 59, 1, 7, "State-Level Delivery SLA (All 27 States)", STEEL)
    write_df_as_table(ws_dd, state_sla_df, 60, 1, "tbl_state_sla", col_formats={"evaluated_orders": FMT_INT, "late_orders": FMT_INT})
    set_col_widths(ws_dd, {"A": 28, "B": 36, "C": 14, "D": 14, "E": 15, "F": 15, "G": 14, "H": 14, "I": 14, "J": 13, "K": 16, "L": 22, "M": 42})

    # --- Data_Sellers ---
    setup_sheet(ws_ds, GRAY_MUTED, hide_grid=False, freeze="A4")
    add_banner(ws_ds, 18, "Supporting Data — Seller Concentration & Active Sellers (≥50 Delivered Orders)",
               "Source: 04_seller_concentration_tiers.csv, 04_top20_sellers.csv, 04_sellers_min50_orders.csv", GRAY_DARK)
    write_df_as_table(ws_ds, seller_tiers_df, 4, 1, "tbl_seller_tiers", col_formats={"seller_count": FMT_INT, "delivered_orders": FMT_INT, "merchandise_revenue": FMT_BRL})
    add_section_hdr(ws_ds, 11, 1, 18, "Top 20 Sellers by Merchandise Revenue", STEEL)
    write_df_as_table(ws_ds, top20_df, 12, 1, "tbl_top20_sellers", col_formats={"delivered_items_sold": FMT_INT, "delivered_orders": FMT_INT, "merchandise_revenue": FMT_BRL, "freight_revenue": FMT_BRL, "gross_merchandise_value": FMT_BRL})
    add_section_hdr(ws_ds, 34, 1, 18, "Active Sellers with ≥50 Delivered Orders (Lookup Table for INDEX/MATCH)", STEEL)
    write_df_as_table(ws_ds, sellers50_df, 35, 1, "tbl_sellers50", col_formats={"delivered_items_sold": FMT_INT, "delivered_orders": FMT_INT, "merchandise_revenue": FMT_BRL, "freight_revenue": FMT_BRL, "gross_merchandise_value": FMT_BRL})
    set_col_widths(ws_ds, {"A": 34, "B": 18, "C": 10, "D": 12, "E": 12, "F": 11, "G": 11, "H": 16, "I": 14, "J": 16, "K": 13, "L": 13, "M": 13, "N": 9, "O": 12, "P": 12, "Q": 12, "R": 12})

    # --- Data_Categories ---
    setup_sheet(ws_dcat, GRAY_MUTED, hide_grid=False, freeze="A4")
    add_banner(ws_dcat, 10, "Supporting Data — All 74 Product Categories (Delivered, All History)",
               "Source: 04_category_performance.csv (includes 'unknown' placeholder & 2 untranslated Portuguese slugs)", GRAY_DARK)
    write_df_as_table(ws_dcat, cats_df, 4, 1, "tbl_categories", col_formats={"items_sold": FMT_INT, "distinct_orders": FMT_INT, "merchandise_revenue": FMT_BRL, "freight_revenue": FMT_BRL, "gross_merchandise_value": FMT_BRL, "avg_item_price": FMT_BRL})
    set_col_widths(ws_dcat, {"A": 44, "B": 12, "C": 14, "D": 18, "E": 16, "F": 18, "G": 14, "H": 14, "I": 15, "J": 14})

    # --- Data_Validation (SQL & Python Verified Baselines) ---
    setup_sheet(ws_dval, GRAY_MUTED, hide_grid=False, freeze="A4")
    add_banner(ws_dval, 5, "Supporting Data — SQL & Python Reconciliation Baselines",
               "Verified values executed directly in PostgreSQL 18.6 (Phase 3) and Python pipeline (Phase 4)", GRAY_DARK)
    val_rows = [
        ("Core Merchandise Revenue (R$)", "2017-01 to 2018-08, delivered", SQL_BASELINES["core_merch_rev"], float(rev_kpis_df.set_index("metric").loc["Merchandise Revenue (R$, price only)", "value"]), 0.01),
        ("Core Freight Revenue (R$)", "2017-01 to 2018-08, delivered", SQL_BASELINES["core_freight_rev"], float(rev_kpis_df.set_index("metric").loc["Freight Revenue (R$)", "value"]), 0.01),
        ("Core GMV (R$, price+freight)", "2017-01 to 2018-08, delivered", SQL_BASELINES["core_gmv"], float(rev_kpis_df.set_index("metric").loc["Gross Merchandise Value (R$, price+freight)", "value"]), 0.01),
        ("Core Delivered Orders", "2017-01 to 2018-08, delivered", SQL_BASELINES["core_delivered_orders"], float(rev_kpis_df.set_index("metric").loc["Delivered Orders", "value"]), 0.0),
        ("All-History Delivered Merch Revenue (R$)", "All history, delivered", SQL_BASELINES["all_merch_rev"], float(cats_df["merchandise_revenue"].sum()), 0.01),
        ("Unique Delivered Customers", "All history, delivered", SQL_BASELINES["all_unique_deliv_customers"], float(ret_sum_df.set_index("metric").loc["Unique Delivered Customers (all history)", "value"]), 0.0),
        ("Raw Repeat Buyers (>=2 orders)", "All history, delivered", SQL_BASELINES["raw_repeat_buyers"], float(ret_sum_df.set_index("metric").loc["Repeat Customers - Raw (>=2 delivered orders)", "value"]), 0.0),
        ("Raw Repeat Purchase Rate", "All history, delivered", SQL_BASELINES["raw_repeat_rate"], float(ret_sum_df.set_index("metric").loc["Repeat Purchase Rate - Raw (%)", "value"]) / 100.0, 0.0005),
        ("Multi-Day Repeat Rate (>=24h)", "All history, delivered", SQL_BASELINES["multiday_repeat_rate"], float(ret_sum_df.set_index("metric").loc["Repeat Purchase Rate - Multi-Day >=24h (%)", "value"]) / 100.0, 0.0005),
        ("Core Late Delivery Rate", "2017-01 to 2018-08, valid timeline", SQL_BASELINES["core_late_rate"], float(deliv_kpi_df.set_index("metric").loc["Late Rate (%)", "value"]) / 100.0, 0.0005),
    ]
    val_df = pd.DataFrame(val_rows, columns=["metric", "population_period", "sql_total", "python_total", "tolerance"])
    write_df_as_table(ws_dval, val_df, 4, 1, "tbl_val_baselines", col_formats={"tolerance": "0.0000"})
    set_col_widths(ws_dval, {"A": 40, "B": 32, "C": 18, "D": 18, "E": 12})

    # =========================================================================
    # SHEET 2: REVENUE ANALYSIS (formulas + SUMIFS + COUNTIFS + RANK.EQ)
    # =========================================================================
    setup_sheet(ws_rev, STEEL, hide_grid=True, freeze="A12")
    add_banner(ws_rev, 11, "Revenue & Growth Analysis (Jan 2017 – Aug 2018)",
               "Delivered orders | Core 20-month operating window | Merchandise Revenue = Item Price (excl. freight) | GMV = Price + Freight | Currency: BRL (R$)", NAVY)

    # Top KPI Strip (rows 5-9)
    add_section_hdr(ws_rev, 4, 1, 11, "Core Window KPI Summary (Live Formulas)", STEEL)
    kpi_labels = [
        ("Merchandise Revenue", "=SUM(C13:C32)", FMT_BRL),
        ("Freight Revenue", "=SUM(D13:D32)", FMT_BRL),
        ("GMV (Price + Freight)", "=SUM(E13:E32)", FMT_BRL),
        ("Delivered Orders", "=SUM(F13:F32)", FMT_INT),
        ("Merchandise AOV", "=IFERROR(SUM(C13:C32)/SUM(F13:F32),0)", FMT_BRL),
        ("Avg Monthly Revenue", "=AVERAGE(C13:C32)", FMT_BRL),
    ]
    for idx, (lbl, fml, fmt) in enumerate(kpi_labels):
        c_start = 1 + (idx * 2 if idx < 5 else 10)
        if idx == 5:
            ws_rev.cell(5, 11, lbl).font = Font(name=FONT_NAME, size=8.5, bold=True, color=TEXT_MUTED)
            ws_rev.cell(5, 11).fill = FILL_LIGHT
            ws_rev.cell(5, 11).alignment = Alignment(horizontal="center", vertical="center")
            ws_rev.cell(6, 11, fml).font = Font(name=FONT_NAME, size=11, bold=True, color=NAVY)
            ws_rev.cell(6, 11).number_format = fmt
            ws_rev.cell(6, 11).fill = FILL_LIGHT
            ws_rev.cell(6, 11).alignment = Alignment(horizontal="center", vertical="center")
            ws_rev.cell(5, 11).border = BORDER_CELL
            ws_rev.cell(6, 11).border = BORDER_CELL
        else:
            ws_rev.merge_cells(start_row=5, start_column=c_start, end_row=5, end_column=c_start + 1)
            ws_rev.merge_cells(start_row=6, start_column=c_start, end_row=6, end_column=c_start + 1)
            lc = ws_rev.cell(5, c_start, lbl)
            lc.font = Font(name=FONT_NAME, size=8.5, bold=True, color=TEXT_MUTED)
            lc.fill = FILL_LIGHT
            lc.alignment = Alignment(horizontal="center", vertical="center")
            vc = ws_rev.cell(6, c_start, fml)
            vc.font = Font(name=FONT_NAME, size=11.5, bold=True, color=NAVY)
            vc.number_format = fmt
            vc.fill = FILL_LIGHT
            vc.alignment = Alignment(horizontal="center", vertical="center")
            for rr in (5, 6):
                for cc in (c_start, c_start + 1):
                    ws_rev.cell(rr, cc).border = BORDER_CELL
    ws_rev.row_dimensions[5].height = 18
    ws_rev.row_dimensions[6].height = 24
    ws_rev.row_dimensions[7].height = 8

    # Monthly table (headers row 12, data rows 13-32, totals row 33)
    add_section_hdr(ws_rev, 10, 1, 11, "Monthly Performance Table (Derived Columns Calculated via Excel Formulas)", NAVY)
    ws_rev.row_dimensions[11].height = 6
    rev_headers = [
        "Year-Month", "Year", "Merchandise Rev (R$)", "Freight Rev (R$)", "GMV (R$)",
        "Delivered Orders", "Unique Customers", "Merch AOV (R$)",
        "MoM Rev Growth %", "Revenue Share %", "Rev Rank"
    ]
    for j, h in enumerate(rev_headers, start=1):
        ws_rev.cell(12, j, h)
    style_header_row(ws_rev, 12, 1, 11, NAVY)

    for i in range(20):
        r = 13 + i
        dm_r = 5 + i  # Data_Monthly tbl_monthly data starts at row 5
        ws_rev.cell(r, 1, f"=Data_Monthly!A{dm_r}")
        ws_rev.cell(r, 2, f"=Data_Monthly!B{dm_r}")
        ws_rev.cell(r, 3, f"=Data_Monthly!G{dm_r}").number_format = FMT_BRL
        ws_rev.cell(r, 4, f"=Data_Monthly!H{dm_r}").number_format = FMT_BRL
        ws_rev.cell(r, 5, f"=C{r}+D{r}").number_format = FMT_BRL
        ws_rev.cell(r, 6, f"=Data_Monthly!D{dm_r}").number_format = FMT_INT
        ws_rev.cell(r, 7, f"=Data_Monthly!E{dm_r}").number_format = FMT_INT
        ws_rev.cell(r, 8, f"=IFERROR(C{r}/F{r},0)").number_format = FMT_BRL
        if i == 0:
            ws_rev.cell(r, 9, "")  # No meaningful prior month inside core window!
        else:
            ws_rev.cell(r, 9, f"=IFERROR((C{r}-C{r-1})/C{r-1},0)").number_format = FMT_PCT
        ws_rev.cell(r, 10, f"=IFERROR(C{r}/$C$33,0)").number_format = FMT_PCT
        ws_rev.cell(r, 11, f"=_xlfn.RANK.EQ(C{r},$C$13:$C$32,0)").number_format = FMT_INT
        fill = FILL_LIGHT if i % 2 == 1 else FILL_WHITE
        for j in range(1, 12):
            cell = ws_rev.cell(r, j)
            cell.font = Font(name=FONT_NAME, size=9.5, color=TEXT_DARK)
            cell.fill = fill
            cell.border = BORDER_CELL
            if j in (1, 2, 11):
                cell.alignment = Alignment(horizontal="center", vertical="center")
        ws_rev.row_dimensions[r].height = 19

    # Totals row 33
    ws_rev.cell(33, 1, "TOTAL / AVG")
    ws_rev.cell(33, 2, "=COUNTA(A13:A32)&\" mos\"")
    ws_rev.cell(33, 3, "=SUM(C13:C32)").number_format = FMT_BRL
    ws_rev.cell(33, 4, "=SUM(D13:D32)").number_format = FMT_BRL
    ws_rev.cell(33, 5, "=SUM(E13:E32)").number_format = FMT_BRL
    ws_rev.cell(33, 6, "=SUM(F13:F32)").number_format = FMT_INT
    ws_rev.cell(33, 7, "=SUM(G13:G32)").number_format = FMT_INT
    ws_rev.cell(33, 8, "=IFERROR(C33/F33,0)").number_format = FMT_BRL
    ws_rev.cell(33, 9, "=AVERAGE(I14:I32)").number_format = FMT_PCT
    ws_rev.cell(33, 10, "=SUM(J13:J32)").number_format = FMT_PCT
    ws_rev.cell(33, 11, "")
    for j in range(1, 12):
        c = ws_rev.cell(33, j)
        c.font = Font(name=FONT_NAME, size=9.5, bold=True, color=NAVY)
        c.fill = FILL_SUBHDR
        c.border = BORDER_TOTAL
        if j in (1, 2):
            c.alignment = Alignment(horizontal="center", vertical="center")
    ws_rev.row_dimensions[33].height = 22

    # Note on 2017-01 MoM
    ws_rev.merge_cells("A34:K34")
    nt = ws_rev.cell(34, 1, "Note: 2017-01 MoM growth is intentionally blank (first complete month of core window; comparing to 2016-12's single delivered order creates a distorted +1,025,573% spike). Unique customers total above is summed monthly appearances — see Customer Retention tab for deduplicated count (93,358).")
    nt.font = Font(name=FONT_NAME, size=8.5, italic=True, color=TEXT_MUTED)
    nt.alignment = Alignment(wrap_text=True, vertical="center")
    ws_rev.row_dimensions[34].height = 26

    # Conditional formatting on MoM Growth % (negative = red, positive = green)
    ws_rev.conditional_formatting.add(
        "I14:I32",
        CellIsRule(operator="lessThan", formula=["0"], fill=FILL_FAIL, font=Font(color=CRIMSON, bold=True)),
    )
    ws_rev.conditional_formatting.add(
        "I14:I32",
        CellIsRule(operator="greaterThanOrEqual", formula=["0"], font=Font(color=GREEN)),
    )

    # Annual Summary using SUMIFS & COUNTIFS (Rows 36-39)
    add_section_hdr(ws_rev, 36, 1, 6, "Annual Summary (SUMIFS / COUNTIFS Demo)", STEEL)
    for j, h in enumerate(["Year", "Months", "Merchandise Rev (R$)", "GMV (R$)", "Delivered Orders", "Avg Monthly Rev (R$)"], start=1):
        ws_rev.cell(37, j, h)
    style_header_row(ws_rev, 37, 1, 6, NAVY)
    for idx, yr in enumerate([2017, 2018]):
        r = 38 + idx
        ws_rev.cell(r, 1, yr).alignment = Alignment(horizontal="center")
        ws_rev.cell(r, 2, f"=COUNTIFS($B$13:$B$32,A{r})").number_format = FMT_INT
        ws_rev.cell(r, 3, f"=SUMIFS($C$13:$C$32,$B$13:$B$32,A{r})").number_format = FMT_BRL
        ws_rev.cell(r, 4, f"=SUMIFS($E$13:$E$32,$B$13:$B$32,A{r})").number_format = FMT_BRL
        ws_rev.cell(r, 5, f"=SUMIFS($F$13:$F$32,$B$13:$B$32,A{r})").number_format = FMT_INT
        ws_rev.cell(r, 6, f"=IFERROR(C{r}/B{r},0)").number_format = FMT_BRL
        for j in range(1, 7):
            ws_rev.cell(r, j).border = BORDER_CELL
            ws_rev.cell(r, j).font = Font(name=FONT_NAME, size=9.5)

    # Revenue Chart + MoM Growth Chart
    ch_rev = LineChart()
    ch_rev.title = "Monthly Merchandise Revenue & GMV (R$)"
    ch_rev.y_axis.number_format = FMT_BRL_INT
    ch_rev.y_axis.majorGridlines = openpyxl.chart.axis.ChartLines()
    ch_rev.add_data(Reference(ws_rev, min_col=3, max_col=3, min_row=12, max_row=32), titles_from_data=True)
    ch_rev.add_data(Reference(ws_rev, min_col=5, max_col=5, min_row=12, max_row=32), titles_from_data=True)
    ch_rev.set_categories(Reference(ws_rev, min_col=1, min_row=13, max_row=32))
    ch_rev.series[0].graphicalProperties.line.solidFill = NAVY
    ch_rev.series[0].graphicalProperties.line.width = 25000
    ch_rev.series[1].graphicalProperties.line.solidFill = STEEL
    ch_rev.series[1].graphicalProperties.line.width = 22000
    ch_rev.width = 19
    ch_rev.height = 9.5
    ch_rev.legend.position = "t"
    ws_rev.add_chart(ch_rev, "A41")

    ch_mom = BarChart()
    ch_mom.type = "col"
    ch_mom.title = "MoM Merchandise Revenue Growth % (2017-02 to 2018-08)"
    ch_mom.y_axis.number_format = "0%"
    ch_mom.add_data(Reference(ws_rev, min_col=9, min_row=14, max_row=32), titles_from_data=False)
    ch_mom.series[0].tx = openpyxl.chart.series.SeriesLabel(v="MoM Growth %")
    ch_mom.series[0].graphicalProperties.solidFill = STEEL
    ch_mom.set_categories(Reference(ws_rev, min_col=1, min_row=14, max_row=32))
    ch_mom.width = 18
    ch_mom.height = 9.5
    ch_mom.legend = None
    ws_rev.add_chart(ch_mom, "G41")

    ws_rev.auto_filter.ref = "A12:K32"
    set_col_widths(ws_rev, {"A": 14, "B": 9, "C": 20, "D": 17, "E": 19, "F": 16, "G": 16, "H": 15, "I": 17, "J": 15, "K": 10})
    ws_rev.print_area = "A1:K59"

    # =========================================================================
    # SHEET 3: CUSTOMER RETENTION (Cohorts, Frequency, RFM)
    # =========================================================================
    setup_sheet(ws_ret, TEAL, hide_grid=True, freeze="A4")
    add_banner(ws_ret, 10, "Customer Retention, Cohort Matrix & RFM Segmentation",
               "Identity: customer_unique_id (NOT customer_id) | All delivered orders (93,358 unique buyers) | Historical behavior — NOT predictive LTV", TEAL)

    add_section_hdr(ws_ret, 4, 1, 5, "Headline Retention KPIs (Live Formulas)", TEAL)
    ret_kpis = [
        ("Unique Delivered Customers", "=Data_Customer!B5", FMT_INT),
        ("One-Time Customers (1 Order)", "=Data_Customer!B6", FMT_INT),
        ("Raw Repeat Customers (>=2 Orders)", "=Data_Customer!B8", FMT_INT),
        ("Raw Repeat Purchase Rate", "=IFERROR(C8/C6,0)", FMT_PCT),
        ("Multi-Day Repeat (>=24h Gap)", "=Data_Customer!B10", FMT_INT),
        ("Multi-Day Repeat Rate (>=24h)", "=IFERROR(C10/C6,0)", FMT_PCT),
        ("Sub-24h-Only Repeat Customers", "=Data_Customer!B12", FMT_INT),
        ("Avg Purchase Frequency (Orders/Buyer)", "=IFERROR(SUMPRODUCT(B18:B22,VALUE({1;2;3;4;6}))/B23,0)", FMT_DEC2),
        ("Median Repeat Interval (All Gaps, d)", "=29.46", FMT_DEC1),
        ("Median Repeat Interval (>=24h, d)", "=71.40", FMT_DEC1),
    ]
    # Better: pull exact avg frequency cleanly from total delivered orders / unique delivered customers
    ret_kpis[7] = ("Avg Delivered Orders / Customer", "=IFERROR(96478/C6,0)", FMT_DEC2)
    style_header_row(ws_ret, 5, 1, 3, NAVY)
    ws_ret.cell(5, 1, "Retention Metric")
    ws_ret.cell(5, 2, "Population / Basis")
    ws_ret.cell(5, 3, "Value")
    ws_ret.merge_cells("D5:E5")
    ws_ret.cell(5, 4, "Notes / Caveat")
    style_header_row(ws_ret, 5, 4, 5, NAVY)

    basis_notes = [
        ("All delivered", "Persistent person ID"),
        ("All delivered", "97.00% buy only once"),
        ("All delivered", "Any time gap"),
        ("All delivered", "Headline repeat rate"),
        ("Sensitivity", "Orders >=24h apart"),
        ("Sensitivity", "Excludes <24h-only repeats"),
        ("Sensitivity", "Flagged — not assumed same session"),
        ("All delivered", "96,478 orders / 93,358 buyers"),
        ("n=3,120 gaps", "Pulled from Phase 4 gaps calc"),
        ("n=2,198 gaps", "Excludes 922 <24h gaps"),
    ]
    for idx, ((lbl, fml, fmt), (pop, note)) in enumerate(zip(ret_kpis, basis_notes)):
        r = 6 + idx
        ws_ret.cell(r, 1, lbl).font = Font(name=FONT_NAME, size=9.5, bold=(idx in (3, 5)))
        ws_ret.cell(r, 2, pop).font = Font(name=FONT_NAME, size=9, color=TEXT_MUTED)
        vc = ws_ret.cell(r, 3, fml)
        vc.font = Font(name=FONT_NAME, size=9.5, bold=(idx in (3, 5)), color=NAVY)
        vc.number_format = fmt
        ws_ret.merge_cells(start_row=r, start_column=4, end_row=r, end_column=5)
        ws_ret.cell(r, 4, note).font = Font(name=FONT_NAME, size=8.5, italic=True, color=TEXT_MUTED)
        for cc in range(1, 6):
            ws_ret.cell(r, cc).border = BORDER_CELL
            ws_ret.cell(r, cc).fill = FILL_LIGHT if idx % 2 == 1 else FILL_WHITE
        ws_ret.row_dimensions[r].height = 18

    # Exact formula override for repeat rate cell referencing row 8 & row 10 safely
    ws_ret.cell(9, 3, "=IFERROR(C8/C6,0)")
    ws_ret.cell(11, 3, "=IFERROR(C10/C6,0)")

    # Right-hand callout box
    ws_ret.merge_cells("G4:J14")
    box = ws_ret.cell(
        4, 7,
        "METHODOLOGY & LIMITATIONS\n\n"
        "• Always use customer_unique_id for repeat analysis (customer_id is 1:1 with order_id and yields 0% repeat).\n\n"
        "• The 24-hour threshold is an analytical sensitivity check, NOT verified shopping-session identification. "
        "Orders within 24 hours may reflect split seller checkouts or separate same-day purchases.\n\n"
        "• Recent cohorts (2018-03 onward) are right-censored (<6 months observable) and excluded from the M0–M6 matrix."
    )
    box.font = Font(name=FONT_NAME, size=9, color=TEXT_DARK)
    box.fill = FILL_WARN
    box.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True, indent=1)
    for rr in range(4, 15):
        for cc in range(7, 11):
            ws_ret.cell(rr, cc).border = BORDER_CELL

    # Purchase Frequency Table (Rows 17-23)
    add_section_hdr(ws_ret, 17, 1, 5, "Purchase Frequency Distribution (Delivered Orders)", STEEL)
    for j, h in enumerate(["Frequency Bucket", "Customers", "% Customers", "Merch Revenue (R$)", "% Revenue"], start=1):
        ws_ret.cell(18, j, h)
    style_header_row(ws_ret, 18, 1, 5, NAVY)
    for i in range(5):
        r = 19 + i
        src = 18 + i  # Data_Customer row
        ws_ret.cell(r, 1, f"=Data_Customer!A{src}")
        ws_ret.cell(r, 2, f"=Data_Customer!B{src}").number_format = FMT_INT
        ws_ret.cell(r, 3, f"=IFERROR(B{r}/$B$24,0)").number_format = FMT_PCT
        ws_ret.cell(r, 4, f"=Data_Customer!C{src}").number_format = FMT_BRL
        ws_ret.cell(r, 5, f"=IFERROR(D{r}/$D$24,0)").number_format = FMT_PCT
        for j in range(1, 6):
            ws_ret.cell(r, j).border = BORDER_CELL
            ws_ret.cell(r, j).font = Font(name=FONT_NAME, size=9.5)
    ws_ret.cell(24, 1, "TOTAL")
    ws_ret.cell(24, 2, "=SUM(B19:B23)").number_format = FMT_INT
    ws_ret.cell(24, 3, "=SUM(C19:C23)").number_format = FMT_PCT
    ws_ret.cell(24, 4, "=SUM(D19:D23)").number_format = FMT_BRL
    ws_ret.cell(24, 5, "=SUM(E19:E23)").number_format = FMT_PCT
    for j in range(1, 6):
        c = ws_ret.cell(24, j)
        c.font = Font(name=FONT_NAME, size=9.5, bold=True, color=NAVY)
        c.fill = FILL_SUBHDR
        c.border = BORDER_TOTAL

    # Cohort Retention Matrix (Rows 26-41, cols A-I)
    add_section_hdr(ws_ret, 26, 1, 9, "Monthly Acquisition Cohort Retention Matrix — M0 to M6 (Conditional Formatting on M1–M6)", TEAL)
    for j, h in enumerate(["Cohort Month", "Cohort Size", "M0", "M1", "M2", "M3", "M4", "M5", "M6"], start=1):
        ws_ret.cell(27, j, h)
    style_header_row(ws_ret, 27, 1, 9, NAVY)
    for i in range(14):
        r = 28 + i
        src = 5 + i
        ws_ret.cell(r, 1, f"=Data_Cohorts!A{src}").alignment = Alignment(horizontal="center")
        ws_ret.cell(r, 2, f"=Data_Cohorts!B{src}").number_format = FMT_INT
        for m_idx in range(7):
            c = ws_ret.cell(r, 3 + m_idx, f"=Data_Cohorts!{get_column_letter(3 + m_idx)}{src}")
            c.number_format = FMT_PCT
            c.alignment = Alignment(horizontal="center")
        for j in range(1, 10):
            ws_ret.cell(r, j).border = BORDER_CELL
            ws_ret.cell(r, j).font = Font(name=FONT_NAME, size=9)
    # 3-color heat scale on M1:M6 (NOT M0 so 100% doesn't wash out 0.1-0.7%!)
    ws_ret.conditional_formatting.add(
        "D28:I41",
        ColorScaleRule(
            start_type="num", start_value=0.0, start_color="FFFFFF",
            mid_type="num", mid_value=0.0035, mid_color="AED6F1",
            end_type="num", end_value=0.0075, end_color="1B4F72",
        ),
    )

    # RFM Segment Summary (Rows 43-52)
    add_section_hdr(ws_ret, 43, 1, 8, "Historical RFM Segment Summary (Observation Date: 2018-09-01 | Not Predictive)", NAVY)
    for j, h in enumerate(["RFM Segment", "Customers", "% Customers", "Merch Revenue (R$)", "% Revenue", "Avg Recency (d)", "Avg Freq", "Avg Monetary (R$)"], start=1):
        ws_ret.cell(44, j, h)
    style_header_row(ws_ret, 44, 1, 8, NAVY)
    for i in range(7):
        r = 45 + i
        src = 35 + i  # Data_Customer row
        ws_ret.cell(r, 1, f"=Data_Customer!A{src}")
        ws_ret.cell(r, 2, f"=Data_Customer!B{src}").number_format = FMT_INT
        ws_ret.cell(r, 3, f"=IFERROR(B{r}/$B$52,0)").number_format = FMT_PCT
        ws_ret.cell(r, 4, f"=Data_Customer!C{src}").number_format = FMT_BRL
        ws_ret.cell(r, 5, f"=IFERROR(D{r}/$D$52,0)").number_format = FMT_PCT
        ws_ret.cell(r, 6, f"=Data_Customer!D{src}").number_format = FMT_DEC1
        ws_ret.cell(r, 7, f"=Data_Customer!E{src}").number_format = FMT_DEC2
        ws_ret.cell(r, 8, f"=Data_Customer!F{src}").number_format = FMT_BRL
        for j in range(1, 9):
            ws_ret.cell(r, j).border = BORDER_CELL
            ws_ret.cell(r, j).font = Font(name=FONT_NAME, size=9.5)
    ws_ret.cell(52, 1, "TOTAL")
    ws_ret.cell(52, 2, "=SUM(B45:B51)").number_format = FMT_INT
    ws_ret.cell(52, 3, "=SUM(C45:C51)").number_format = FMT_PCT
    ws_ret.cell(52, 4, "=SUM(D45:D51)").number_format = FMT_BRL
    ws_ret.cell(52, 5, "=SUM(E45:E51)").number_format = FMT_PCT
    for j in range(1, 9):
        c = ws_ret.cell(52, j)
        c.font = Font(name=FONT_NAME, size=9.5, bold=True, color=NAVY)
        c.fill = FILL_SUBHDR
        c.border = BORDER_TOTAL

    # Chart: RFM Customer % vs Revenue %
    ch_rfm = BarChart()
    ch_rfm.type = "bar"
    ch_rfm.title = "RFM Segments: Customer Share vs. Revenue Share"
    ch_rfm.x_axis.number_format = "0%"
    ch_rfm.add_data(Reference(ws_ret, min_col=3, max_col=3, min_row=44, max_row=51), titles_from_data=True)
    ch_rfm.add_data(Reference(ws_ret, min_col=5, max_col=5, min_row=44, max_row=51), titles_from_data=True)
    ch_rfm.set_categories(Reference(ws_ret, min_col=1, min_row=45, max_row=51))
    ch_rfm.series[0].graphicalProperties.solidFill = STEEL
    ch_rfm.series[1].graphicalProperties.solidFill = NAVY
    ch_rfm.width = 16.5
    ch_rfm.height = 9.5
    ws_ret.add_chart(ch_rfm, "A54")

    set_col_widths(ws_ret, {"A": 32, "B": 15, "C": 14, "D": 18, "E": 13, "F": 15, "G": 11, "H": 16, "I": 11, "J": 12})
    ws_ret.print_area = "A1:J72"

    # =========================================================================
    # SHEET 4: DELIVERY SATISFACTION (Primary Investigation)
    # =========================================================================
    setup_sheet(ws_del, AMBER, hide_grid=True, freeze="A4")
    add_banner(ws_del, 9, "Delivery Performance & Customer Satisfaction (Primary Investigation)",
               "Core window valid delivered orders (n=96,184) | IMPORTANT: Observational association does NOT prove causation", AMBER)

    add_section_hdr(ws_del, 4, 1, 4, "Delivery SLA Summary (Live Formulas)", NAVY)
    style_header_row(ws_del, 5, 1, 3, STEEL)
    ws_del.cell(5, 1, "SLA Metric")
    ws_del.cell(5, 2, "Value")
    ws_del.cell(5, 3, "Unit / Source")
    ws_del.merge_cells("C5:D5")

    del_summary = [
        ("Evaluated Delivered Orders", "=Data_Delivery!B5", FMT_INT, "Valid timeline, core window"),
        ("On-Time Orders", "=Data_Delivery!B6", FMT_INT, "delivered_date <= estimated_date"),
        ("Late Orders", "=Data_Delivery!B8", FMT_INT, "delivered_date > estimated_date"),
        ("On-Time Delivery %", "=IFERROR(B7/B6,0)", FMT_PCT, "Live formula"),
        ("Late Delivery %", "=IFERROR(B8/B6,0)", FMT_PCT, "Live formula"),
        ("Avg Actual Delivery Duration", "=Data_Delivery!B10", FMT_DEC2, "Calendar days (purchase → delivery)"),
        ("Avg Estimated Duration", "=Data_Delivery!B12", FMT_DEC2, "Calendar days (purchase → estimate)"),
        ("Avg Delivery Delay (Actual − Est.)", "=Data_Delivery!B13", FMT_DEC2, "Negative = early on average"),
        ("Overall Avg Review (All Delivered)", "=4.16", FMT_STAR, "Core window delivered orders"),
    ]
    for idx, (lbl, fml, fmt, unit) in enumerate(del_summary):
        r = 6 + idx
        ws_del.cell(r, 1, lbl).font = Font(name=FONT_NAME, size=9.5, bold=(idx in (3, 4)))
        vc = ws_del.cell(r, 2, fml)
        vc.font = Font(name=FONT_NAME, size=9.5, bold=(idx in (3, 4)), color=NAVY)
        vc.number_format = fmt
        ws_del.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4)
        ws_del.cell(r, 3, unit).font = Font(name=FONT_NAME, size=8.5, italic=True, color=TEXT_MUTED)
        for cc in range(1, 5):
            ws_del.cell(r, cc).border = BORDER_CELL
            ws_del.cell(r, cc).fill = FILL_LIGHT if idx % 2 == 1 else FILL_WHITE

    # Statistical comparison tables (A & B kept clearly separated!)
    add_section_hdr(ws_del, 4, 6, 9, "A. All Available Reviews (Unrestricted)", CRIMSON)
    style_header_row(ws_del, 5, 6, 9, NAVY)
    for j, h in enumerate(["Metric", "On Time", "Late", "Diff (Late−OnTime)"], start=6):
        ws_del.cell(5, j, h)
    comp_a = [
        ("Sample Size (Reviews)", "=Data_Delivery!C19", "=Data_Delivery!D19", "=H6-G6", FMT_INT),
        ("Avg Review Score (1–5★)", "=Data_Delivery!E19", "=Data_Delivery!F19", "=H7-G7", FMT_DEC2),
        ("Low-Rating Share (1–2★)", "=Data_Delivery!E20/100", "=Data_Delivery!F20/100", "=H8-G8", FMT_PCT),
        ("Mann–Whitney U p-value", "< 1e-300", "r_rb = -0.6381", "Significant", "@"),
        ("95% CI (1–2★ Diff)", "z = 123.06", "[+51.96, +54.36] pp", "Large effect", "@"),
    ]
    for idx, (m, ot, lt, df_fml, fmt) in enumerate(comp_a):
        r = 6 + idx
        ws_del.cell(r, 6, m).font = Font(name=FONT_NAME, size=9)
        c1, c2, c3 = ws_del.cell(r, 7, ot), ws_del.cell(r, 8, lt), ws_del.cell(r, 9, df_fml)
        for cc in (c1, c2, c3):
            cc.number_format = fmt
            cc.font = Font(name=FONT_NAME, size=9, bold=(idx in (1, 2)))
            cc.alignment = Alignment(horizontal="center")
        for cc in range(6, 10):
            ws_del.cell(r, cc).border = BORDER_CELL

    add_section_hdr(ws_del, 12, 6, 9, "B. Post-Delivery Reviews Only (Sensitivity)", STEEL)
    style_header_row(ws_del, 13, 6, 9, NAVY)
    for j, h in enumerate(["Metric", "On Time", "Late", "Diff (Late−OnTime)"], start=6):
        ws_del.cell(13, j, h)
    comp_b = [
        ("Sample Size (Reviews)", "=Data_Delivery!C22", "=Data_Delivery!D22", "=H14-G14", FMT_INT),
        ("Avg Review Score (1–5★)", "=Data_Delivery!E22", "=Data_Delivery!F22", "=H15-G15", FMT_DEC2),
        ("Low-Rating Share (1–2★)", "=Data_Delivery!E23/100", "=Data_Delivery!F23/100", "=H16-G16", FMT_PCT),
        ("Mann–Whitney U p-value", "1.78e-49", "r_rb = -0.2299", "Significant", "@"),
    ]
    for idx, (m, ot, lt, df_fml, fmt) in enumerate(comp_b):
        r = 14 + idx
        ws_del.cell(r, 6, m).font = Font(name=FONT_NAME, size=9)
        for cc, v in [(7, ot), (8, lt), (9, df_fml)]:
            cell = ws_del.cell(r, cc, v)
            cell.number_format = fmt
            cell.font = Font(name=FONT_NAME, size=9, bold=(idx in (1, 2)))
            cell.alignment = Alignment(horizontal="center")
        for cc in range(6, 10):
            ws_del.cell(r, cc).border = BORDER_CELL

    # Note on survey timing bias
    ws_del.merge_cells("A18:I18")
    wb_note = ws_del.cell(18, 1, "CRITICAL SURVEY TIMING BIAS: 83.6% of late-order reviews (5,357 / 6,406)—and 100% of orders 15+ days late—were triggered BEFORE delivery arrived. Excluding pre-delivery reviews removes almost all severely delayed orders! Observational association ≠ causation.")
    wb_note.font = Font(name=FONT_NAME, size=8.5, bold=True, color="7D6608")
    wb_note.fill = FILL_WARN
    wb_note.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
    ws_del.row_dimensions[18].height = 28

    # Delivery Delay Buckets (Rows 20-28)
    add_section_hdr(ws_del, 20, 1, 8, "Review Score & Pre-Delivery Survey Share by Delay Bucket", NAVY)
    for j, h in enumerate(["Delay Bucket", "Orders", "Reviews (All)", "Avg Score (All)", "% 1–2★ (All)", "Post-Deliv (n)", "% Pre-Deliv Survey", "Avg Post-Deliv"], start=1):
        ws_del.cell(21, j, h)
    style_header_row(ws_del, 21, 1, 8, NAVY)
    for i in range(7):
        r = 22 + i
        src = 28 + i  # Data_Delivery row
        ws_del.cell(r, 1, f"=Data_Delivery!A{src}")
        ws_del.cell(r, 2, f"=Data_Delivery!B{src}").number_format = FMT_INT
        ws_del.cell(r, 3, f"=Data_Delivery!C{src}").number_format = FMT_INT
        ws_del.cell(r, 4, f"=Data_Delivery!D{src}").number_format = FMT_DEC2
        ws_del.cell(r, 5, f"=Data_Delivery!E{src}/100").number_format = FMT_PCT
        ws_del.cell(r, 6, f"=Data_Delivery!F{src}").number_format = FMT_INT
        ws_del.cell(r, 7, f"=Data_Delivery!G{src}/100").number_format = FMT_PCT1
        ws_del.cell(r, 8, f'=IF(Data_Delivery!H{src}="","N/A",Data_Delivery!H{src})').number_format = FMT_DEC2
        for j in range(1, 9):
            ws_del.cell(r, j).border = BORDER_CELL
            ws_del.cell(r, j).font = Font(name=FONT_NAME, size=9.5)

    # Charts Row (Rows 30-46)
    ch_late = LineChart()
    ch_late.title = "Monthly Late Delivery Rate (%)"
    ch_late.y_axis.number_format = "0%"
    # Helper data directly from Data_Delivery rows 38-57 -> put scaled %? Actually Data_Delivery F is 0..19%, so label explicitly or use clean number
    ch_late.y_axis.title = "Late Rate (%)"
    ch_late.add_data(Reference(ws_dd, min_col=6, min_row=37, max_row=57), titles_from_data=True)
    ch_late.set_categories(Reference(ws_dd, min_col=1, min_row=38, max_row=57))
    ch_late.series[0].graphicalProperties.line.solidFill = CRIMSON
    ch_late.series[0].graphicalProperties.line.width = 24000
    ch_late.legend = None
    ch_late.width = 15.5
    ch_late.height = 8.5
    ws_del.add_chart(ch_late, "A30")

    ch_bkt = BarChart()
    ch_bkt.type = "col"
    ch_bkt.title = "Avg Review Score by Delay Bucket (All Reviews)"
    ch_bkt.y_axis.scaling.min = 0
    ch_bkt.y_axis.scaling.max = 5
    ch_bkt.add_data(Reference(ws_del, min_col=4, min_row=21, max_row=28), titles_from_data=True)
    ch_bkt.set_categories(Reference(ws_del, min_col=1, min_row=22, max_row=28))
    ch_bkt.series[0].graphicalProperties.solidFill = STEEL
    ch_bkt.legend = None
    ch_bkt.width = 15.5
    ch_bkt.height = 8.5
    ws_del.add_chart(ch_bkt, "F30")

    # State-Level Table (Rows 48-76, all 27 states!)
    add_section_hdr(ws_del, 48, 1, 7, "State-Level Delivery Performance (All 27 Brazilian States — Conditional Formatting on Late %)", STEEL)
    for j, h in enumerate(["State", "Evaluated Orders", "Late Orders", "Late Rate %", "Avg Deliv Days", "Avg Delay Days", "Avg Review Score"], start=1):
        ws_del.cell(49, j, h)
    style_header_row(ws_del, 49, 1, 7, NAVY)
    for i in range(27):
        r = 50 + i
        src = 61 + i  # Data_Delivery row
        ws_del.cell(r, 1, f"=Data_Delivery!A{src}").alignment = Alignment(horizontal="center")
        ws_del.cell(r, 2, f"=Data_Delivery!B{src}").number_format = FMT_INT
        ws_del.cell(r, 3, f"=Data_Delivery!C{src}").number_format = FMT_INT
        ws_del.cell(r, 4, f"=IFERROR(C{r}/B{r},0)").number_format = FMT_PCT
        ws_del.cell(r, 5, f"=Data_Delivery!D{src}").number_format = FMT_DEC1
        ws_del.cell(r, 6, f"=Data_Delivery!E{src}").number_format = FMT_DEC1
        ws_del.cell(r, 7, f"=Data_Delivery!F{src}").number_format = FMT_DEC2
        for j in range(1, 8):
            ws_del.cell(r, j).border = BORDER_CELL
            ws_del.cell(r, j).font = Font(name=FONT_NAME, size=9)
    ws_del.conditional_formatting.add(
        "D50:D76",
        CellIsRule(operator="greaterThanOrEqual", formula=["0.12"], fill=FILL_FAIL, font=Font(color=CRIMSON, bold=True)),
    )
    ws_del.conditional_formatting.add(
        "D50:D76",
        CellIsRule(operator="between", formula=["0.08", "0.1199"], fill=FILL_WARN, font=Font(color="7D6608")),
    )
    ws_del.auto_filter.ref = "A49:G76"

    set_col_widths(ws_del, {"A": 26, "B": 15, "C": 14, "D": 15, "E": 14, "F": 22, "G": 16, "H": 16, "I": 18})
    ws_del.print_area = "A1:I77"

    # =========================================================================
    # SHEET 5: SELLER CATEGORY (Pareto + INDEX/MATCH Lookup Demo)
    # =========================================================================
    setup_sheet(ws_sel, SLATE, hide_grid=True, freeze="A4")
    add_banner(ws_sel, 10, "Seller Concentration & Category Performance",
               "All delivered orders (2,970 active sellers, 74 categories) | Note: 1,278 multi-seller orders share 1 order-level review score", SLATE)

    add_section_hdr(ws_sel, 4, 1, 6, "Seller Revenue Concentration Tiers (Pareto Analysis)", NAVY)
    for j, h in enumerate(["Seller Tier", "Seller Count", "Delivered Orders", "Merch Revenue (R$)", "Revenue Share %", "Cum. Share %"], start=1):
        ws_sel.cell(5, j, h)
    style_header_row(ws_sel, 5, 1, 6, NAVY)
    for i in range(5):
        r = 6 + i
        src = 5 + i
        ws_sel.cell(r, 1, f"=Data_Sellers!A{src}")
        ws_sel.cell(r, 2, f"=Data_Sellers!B{src}").number_format = FMT_INT
        ws_sel.cell(r, 3, f"=Data_Sellers!C{src}").number_format = FMT_INT
        ws_sel.cell(r, 4, f"=Data_Sellers!D{src}").number_format = FMT_BRL
        ws_sel.cell(r, 5, f"=IFERROR(D{r}/$D$11,0)").number_format = FMT_PCT
        ws_sel.cell(r, 6, "=E6" if i == 0 else f"=F{r-1}+E{r}").number_format = FMT_PCT
        for j in range(1, 7):
            ws_sel.cell(r, j).border = BORDER_CELL
            ws_sel.cell(r, j).font = Font(name=FONT_NAME, size=9.5)
    ws_sel.cell(11, 1, "TOTAL")
    ws_sel.cell(11, 2, "=SUM(B6:B10)").number_format = FMT_INT
    ws_sel.cell(11, 3, "=SUM(C6:C10)").number_format = FMT_INT
    ws_sel.cell(11, 4, "=SUM(D6:D10)").number_format = FMT_BRL
    ws_sel.cell(11, 5, "=SUM(E6:E10)").number_format = FMT_PCT
    for j in range(1, 7):
        c = ws_sel.cell(11, j)
        c.font = Font(name=FONT_NAME, size=9.5, bold=True, color=NAVY)
        c.fill = FILL_SUBHDR
        c.border = BORDER_TOTAL

    # Interactive INDEX/MATCH Seller Lookup Panel (Cols H-J)
    add_section_hdr(ws_sel, 4, 8, 10, "Interactive Seller Lookup (INDEX/MATCH)", TEAL)
    ws_sel.cell(5, 8, "Enter Seller ID (Top 20 or ≥50 ord):").font = Font(name=FONT_NAME, size=8.5, bold=True)
    ws_sel.merge_cells("H5:I5")
    inp_sid = ws_sel.cell(5, 10, "7c67e1448b00f6e969d365cea6b010ab")  # Top-5 risk seller!
    inp_sid.fill = FILL_INPUT
    inp_sid.font = Font(name=FONT_NAME, size=8, color="0000FF")
    inp_sid.border = BORDER_CELL
    lookup_rows = [
        ("Seller State", '=IFERROR(INDEX(Data_Sellers!$C$36:$C$460,MATCH($J$5,Data_Sellers!$A$36:$A$460,0)),"Not found")', "@"),
        ("Delivered Orders", '=IFERROR(INDEX(Data_Sellers!$E$36:$E$460,MATCH($J$5,Data_Sellers!$A$36:$A$460,0)),0)', FMT_INT),
        ("Merch Revenue (R$)", '=IFERROR(INDEX(Data_Sellers!$H$36:$H$460,MATCH($J$5,Data_Sellers!$A$36:$A$460,0)),0)', FMT_BRL),
        ("Late Dispatch %", '=IFERROR(INDEX(Data_Sellers!$K$36:$K$460,MATCH($J$5,Data_Sellers!$A$36:$A$460,0))/100,0)', FMT_PCT),
        ("Avg Order Review", '=IFERROR(INDEX(Data_Sellers!$M$36:$M$460,MATCH($J$5,Data_Sellers!$A$36:$A$460,0)),0)', FMT_STAR),
    ]
    for idx, (lbl, fml, fmt) in enumerate(lookup_rows):
        rr = 6 + idx
        ws_sel.merge_cells(start_row=rr, start_column=8, end_row=rr, end_column=9)
        ws_sel.cell(rr, 8, lbl).font = Font(name=FONT_NAME, size=9)
        vc = ws_sel.cell(rr, 10, fml)
        vc.number_format = fmt
        vc.font = Font(name=FONT_NAME, size=9.5, bold=True, color=NAVY)
        for cc in (8, 9, 10):
            ws_sel.cell(rr, cc).border = BORDER_CELL

    # Charts: Seller Tier Concentration + Top 10 Categories
    ch_stier = BarChart()
    ch_stier.type = "col"
    ch_stier.title = "Seller Revenue Share by Tier (%)"
    ch_stier.y_axis.number_format = "0%"
    ch_stier.add_data(Reference(ws_sel, min_col=5, min_row=5, max_row=10), titles_from_data=True)
    ch_stier.set_categories(Reference(ws_sel, min_col=1, min_row=6, max_row=10))
    ch_stier.series[0].graphicalProperties.solidFill = NAVY
    ch_stier.legend = None
    ch_stier.width = 14.5
    ch_stier.height = 8.0
    ws_sel.add_chart(ch_stier, "A13")

    ch_cat = BarChart()
    ch_cat.type = "bar"
    ch_cat.title = "Top 10 Categories — Merchandise Revenue (R$)"
    ch_cat.x_axis.number_format = FMT_BRL_INT
    ch_cat.add_data(Reference(ws_dcat, min_col=4, min_row=4, max_row=14), titles_from_data=True)
    ch_cat.set_categories(Reference(ws_dcat, min_col=1, min_row=5, max_row=14))
    ch_cat.series[0].graphicalProperties.solidFill = STEEL
    ch_cat.legend = None
    ch_cat.width = 16.5
    ch_cat.height = 8.0
    ws_sel.add_chart(ch_cat, "F13")

    # Top 15 Categories Table (Rows 29-45)
    add_section_hdr(ws_sel, 29, 1, 8, "Top 15 Product Categories — Revenue, Late Delivery & Review Risk", STEEL)
    for j, h in enumerate(["Category", "Items Sold", "Orders", "Merch Revenue (R$)", "Share %", "Avg Item Price", "Late Deliv %", "Avg Review"], start=1):
        ws_sel.cell(30, j, h)
    style_header_row(ws_sel, 30, 1, 8, NAVY)
    for i in range(15):
        r = 31 + i
        src = 5 + i
        ws_sel.cell(r, 1, f"=Data_Categories!A{src}")
        ws_sel.cell(r, 2, f"=Data_Categories!B{src}").number_format = FMT_INT
        ws_sel.cell(r, 3, f"=Data_Categories!C{src}").number_format = FMT_INT
        ws_sel.cell(r, 4, f"=Data_Categories!D{src}").number_format = FMT_BRL
        ws_sel.cell(r, 5, f"=IFERROR(D{r}/SUM(Data_Categories!$D$5:$D$78),0)").number_format = FMT_PCT
        ws_sel.cell(r, 6, f"=Data_Categories!G{src}").number_format = FMT_BRL
        ws_sel.cell(r, 7, f"=Data_Categories!H{src}/100").number_format = FMT_PCT
        ws_sel.cell(r, 8, f"=Data_Categories!I{src}").number_format = FMT_DEC2
        for j in range(1, 9):
            ws_sel.cell(r, j).border = BORDER_CELL
            ws_sel.cell(r, j).font = Font(name=FONT_NAME, size=9)
    ws_sel.conditional_formatting.add("H31:H45", CellIsRule(operator="lessThan", formula=["4.0"], fill=FILL_FAIL, font=Font(color=CRIMSON, bold=True)))

    # Top 20 Sellers Table (Rows 47-68)
    add_section_hdr(ws_sel, 47, 1, 8, "Top 20 Sellers by Merchandise Revenue (Shared Order-Level Reviews on Multi-Seller Orders)", NAVY)
    for j, h in enumerate(["Rank", "Seller ID", "City", "State", "Delivered Orders", "Merch Revenue (R$)", "Late Dispatch %", "Avg Review"], start=1):
        ws_sel.cell(48, j, h)
    style_header_row(ws_sel, 48, 1, 8, NAVY)
    for i in range(20):
        r = 49 + i
        src = 13 + i  # Data_Sellers tbl_top20_sellers
        ws_sel.cell(r, 1, f"=Data_Sellers!N{src}").number_format = FMT_INT
        ws_sel.cell(r, 2, f"=Data_Sellers!A{src}")
        ws_sel.cell(r, 3, f"=Data_Sellers!B{src}")
        ws_sel.cell(r, 4, f"=Data_Sellers!C{src}").alignment = Alignment(horizontal="center")
        ws_sel.cell(r, 5, f"=Data_Sellers!E{src}").number_format = FMT_INT
        ws_sel.cell(r, 6, f"=Data_Sellers!H{src}").number_format = FMT_BRL
        ws_sel.cell(r, 7, f"=Data_Sellers!K{src}/100").number_format = FMT_PCT
        ws_sel.cell(r, 8, f"=Data_Sellers!M{src}").number_format = FMT_DEC2
        for j in range(1, 9):
            ws_sel.cell(r, j).border = BORDER_CELL
            ws_sel.cell(r, j).font = Font(name=FONT_NAME, size=8.5)
    ws_sel.conditional_formatting.add("G49:G68", CellIsRule(operator="greaterThanOrEqual", formula=["0.15"], fill=FILL_FAIL, font=Font(color=CRIMSON, bold=True)))

    set_col_widths(ws_sel, {"A": 26, "B": 34, "C": 18, "D": 18, "E": 15, "F": 18, "G": 14, "H": 14, "I": 12, "J": 24})
    ws_sel.print_area = "A1:J69"

    # =========================================================================
    # SHEET 6: SCENARIO MODEL (Interactive Inputs + Data Validation)
    # =========================================================================
    setup_sheet(ws_scn, GREEN, hide_grid=True, freeze="A4")
    add_banner(ws_scn, 6, "Interactive Business Scenario Model (ILLUSTRATIVE ONLY — NOT Forecasts or Profit)",
               "Change blue shaded assumption cells to recalculate impacts automatically in Excel | No fabricated costs, margins, or CAC", GREEN)

    # Legend
    ws_scn.cell(4, 1, "Cell Legend:").font = Font(name=FONT_NAME, size=9, bold=True)
    li = ws_scn.cell(4, 2, "Editable Assumption")
    li.fill = FILL_INPUT; li.font = Font(name=FONT_NAME, size=9, color="0000FF"); li.border = BORDER_CELL; li.alignment = Alignment(horizontal="center")
    lo = ws_scn.cell(4, 3, "Formula Output")
    lo.fill = FILL_LIGHT; lo.font = Font(name=FONT_NAME, size=9, bold=True, color=NAVY); lo.border = BORDER_CELL; lo.alignment = Alignment(horizontal="center")

    # Section A: Customer Retention Opportunity
    add_section_hdr(ws_scn, 6, 1, 6, "A. Customer Retention Scenario (Illustrative Incremental Merchandise Revenue)", GREEN)
    for j, h in enumerate(["Parameter / Output", "Low Case", "Base Case", "High Case", "Unit / Notes", "Type"], start=1):
        ws_scn.cell(7, j, h)
    style_header_row(ws_scn, 7, 1, 6, NAVY)

    ret_inputs = [
        ("Eligible Customer Population", 93358, 93358, 93358, "All delivered unique buyers", "Input", FMT_INT),
        ("Baseline Multi-Day Repeat Rate", 0.0213, 0.0213, 0.0213, "Orders >=24h apart", "Input", FMT_PCT),
        ("Assumed Improvement (+pp)", 0.0025, 0.0050, 0.0100, "Percentage-point lift", "Input", FMT_PCT),
        ("Assumed Merchandise AOV (R$)", 137.00, 137.00, 137.00, "Core-window merch AOV", "Input", FMT_BRL),
    ]
    for i, (lbl, lo_v, ba_v, hi_v, note, typ, fmt) in enumerate(ret_inputs):
        r = 8 + i
        ws_scn.cell(r, 1, lbl).font = Font(name=FONT_NAME, size=9.5)
        for col, v in [(2, lo_v), (3, ba_v), (4, hi_v)]:
            c = ws_scn.cell(r, col, v)
            c.fill = FILL_INPUT; c.font = Font(name=FONT_NAME, size=9.5, color="0000FF"); c.number_format = fmt; c.border = BORDER_CELL; c.alignment = Alignment(horizontal="right")
        ws_scn.cell(r, 5, note).font = Font(name=FONT_NAME, size=8.5, italic=True, color=TEXT_MUTED)
        ws_scn.cell(r, 6, typ).alignment = Alignment(horizontal="center")
        for col in (1, 5, 6):
            ws_scn.cell(r, col).border = BORDER_CELL

    ret_outputs = [
        ("Scenario Repeat Rate", "=B9+B10", "=C9+C10", "=D9+D10", "Baseline + improvement", FMT_PCT),
        ("Baseline Expected Repeat Buyers", "=ROUND(B8*B9,0)", "=ROUND(C8*C9,0)", "=ROUND(D8*D9,0)", "Rounded whole buyers", FMT_INT),
        ("Scenario Expected Repeat Buyers", "=ROUND(B8*B12,0)", "=ROUND(C8*C12,0)", "=ROUND(D8*D12,0)", "Rounded whole buyers", FMT_INT),
        ("Incremental Repeat Buyers", "=B14-B13", "=C14-C13", "=D14-D13", "Additional buyers", FMT_INT),
        ("Illustrative Incremental Merch Rev (R$)", "=B15*B11", "=C15*C11", "=D15*D11", "NOT profit / NOT forecast", FMT_BRL),
        ("% of Core Merch Revenue", "=IFERROR(B16/'Revenue Analysis'!$C$33,0)", "=IFERROR(C16/'Revenue Analysis'!$C$33,0)", "=IFERROR(D16/'Revenue Analysis'!$C$33,0)", "Relative to R$ 13.18M", FMT_PCT),
    ]
    for i, (lbl, fb, fc, fd, note, fmt) in enumerate(ret_outputs):
        r = 12 + i
        ws_scn.cell(r, 1, lbl).font = Font(name=FONT_NAME, size=9.5, bold=(i in (3, 4)))
        for col, fml in [(2, fb), (3, fc), (4, fd)]:
            c = ws_scn.cell(r, col, fml)
            c.fill = FILL_LIGHT; c.font = Font(name=FONT_NAME, size=9.5, bold=(i in (3, 4)), color=NAVY); c.number_format = fmt; c.border = BORDER_CELL
        ws_scn.cell(r, 5, note).font = Font(name=FONT_NAME, size=8.5, italic=True, color=TEXT_MUTED)
        ws_scn.cell(r, 6, "Formula").alignment = Alignment(horizontal="center")
        for col in (1, 5, 6):
            ws_scn.cell(r, col).border = BORDER_CELL

    # Section B: Delivery Performance Opportunity
    add_section_hdr(ws_scn, 20, 1, 6, "B. Delivery Performance Scenario (Illustrative Low-Review Reduction — Non-Causal)", STEEL)
    for j, h in enumerate(["Parameter / Output", "Low Case", "Base Case", "High Case", "Unit / Notes", "Type"], start=1):
        ws_scn.cell(21, j, h)
    style_header_row(ws_scn, 21, 1, 6, NAVY)

    del_inputs = [
        ("Eligible Delivered Orders", 96184, 96184, 96184, "Core window valid timelines", "Input", FMT_INT),
        ("Baseline Late Delivery Rate", 0.0679, 0.0679, 0.0679, "Observed core late rate", "Input", FMT_PCT),
        ("Target Late Delivery Rate", 0.0550, 0.0450, 0.0300, "Must be <= baseline", "Input", FMT_PCT),
        ("Assumed Low-Review % (Late)", 0.6241, 0.6241, 0.6241, "All-reviews observed rate", "Input", FMT_PCT),
        ("Assumed Low-Review % (On Time)", 0.0925, 0.0925, 0.0925, "All-reviews observed rate", "Input", FMT_PCT),
    ]
    for i, (lbl, lo_v, ba_v, hi_v, note, typ, fmt) in enumerate(del_inputs):
        r = 22 + i
        ws_scn.cell(r, 1, lbl).font = Font(name=FONT_NAME, size=9.5)
        for col, v in [(2, lo_v), (3, ba_v), (4, hi_v)]:
            c = ws_scn.cell(r, col, v)
            c.fill = FILL_INPUT; c.font = Font(name=FONT_NAME, size=9.5, color="0000FF"); c.number_format = fmt; c.border = BORDER_CELL
        ws_scn.cell(r, 5, note).font = Font(name=FONT_NAME, size=8.5, italic=True, color=TEXT_MUTED)
        ws_scn.cell(r, 6, typ).alignment = Alignment(horizontal="center")
        for col in (1, 5, 6):
            ws_scn.cell(r, col).border = BORDER_CELL

    del_outputs = [
        ("Baseline Late Orders", "=ROUND(B22*B23,0)", "=ROUND(C22*C23,0)", "=ROUND(D22*D23,0)", "Current late volume", FMT_INT),
        ("Target Late Orders", "=ROUND(B22*B24,0)", "=ROUND(C22*C24,0)", "=ROUND(D22*D24,0)", "Target late volume", FMT_INT),
        ("Avoided Late Orders", "=B27-B28", "=C27-C28", "=D27-D28", "Illustrative reduction", FMT_INT),
        ("Baseline Expected Low Reviews (1–2★)", "=ROUND((B27*B25)+((B22-B27)*B26),0)", "=ROUND((C27*C25)+((C22-C27)*C26),0)", "=ROUND((D27*D25)+((D22-D27)*D26),0)", "Assumption-based", FMT_INT),
        ("Target Expected Low Reviews (1–2★)", "=ROUND((B28*B25)+((B22-B28)*B26),0)", "=ROUND((C28*C25)+((C22-C28)*C26),0)", "=ROUND((D28*D25)+((D22-D28)*D26),0)", "Assumption-based", FMT_INT),
        ("Illustrative Avoided Low Reviews", "=B30-B31", "=C30-C31", "=D30-D31", "NOT a causal guarantee!", FMT_INT),
    ]
    for i, (lbl, fb, fc, fd, note, fmt) in enumerate(del_outputs):
        r = 27 + i
        ws_scn.cell(r, 1, lbl).font = Font(name=FONT_NAME, size=9.5, bold=(i in (2, 5)))
        for col, fml in [(2, fb), (3, fc), (4, fd)]:
            c = ws_scn.cell(r, col, fml)
            c.fill = FILL_LIGHT; c.font = Font(name=FONT_NAME, size=9.5, bold=(i in (2, 5)), color=NAVY); c.number_format = fmt; c.border = BORDER_CELL
        ws_scn.cell(r, 5, note).font = Font(name=FONT_NAME, size=8.5, italic=True, color=TEXT_MUTED)
        ws_scn.cell(r, 6, "Formula").alignment = Alignment(horizontal="center")
        for col in (1, 5, 6):
            ws_scn.cell(r, col).border = BORDER_CELL

    # Data Validations on percentage assumptions (0% to 50% / 0% to 100%)
    dv_pct = DataValidation(type="decimal", operator="between", formula1="0", formula2="0.5", allow_blank=False)
    dv_pct.error = "Enter a decimal percentage between 0% (0.00) and 50% (0.50)."
    dv_pct.errorTitle = "Invalid Percentage"
    ws_scn.add_data_validation(dv_pct)
    dv_pct.add("B9:D10")
    dv_pct.add("B23:D24")

    dv_pct100 = DataValidation(type="decimal", operator="between", formula1="0", formula2="1", allow_blank=False)
    ws_scn.add_data_validation(dv_pct100)
    dv_pct100.add("B25:D26")

    # Scenario Chart
    ch_scn = BarChart()
    ch_scn.type = "col"
    ch_scn.title = "Illustrative Incremental Merchandise Revenue (R$)"
    ch_scn.y_axis.number_format = FMT_BRL_INT
    ch_scn.add_data(Reference(ws_scn, min_col=2, max_col=4, min_row=16, max_row=16), from_rows=True, titles_from_data=False)
    ch_scn.set_categories(Reference(ws_scn, min_col=2, max_col=4, min_row=7, max_row=7))
    ch_scn.series[0].graphicalProperties.solidFill = GREEN
    ch_scn.legend = None
    ch_scn.width = 16
    ch_scn.height = 8.5
    ws_scn.add_chart(ch_scn, "A34")

    set_col_widths(ws_scn, {"A": 38, "B": 16, "C": 16, "D": 16, "E": 28, "F": 11})
    ws_scn.print_area = "A1:F52"

    # =========================================================================
    # SHEET 7: RECONCILIATION (SQL vs Python vs Excel — Live PASS/FAIL)
    # =========================================================================
    setup_sheet(ws_rec, PURPLE, hide_grid=True, freeze="A5")
    add_banner(ws_rec, 9, "Cross-Layer Audit & Reconciliation (SQL vs. Python vs. Excel)",
               "Compares equivalent populations & windows only | Formula-based PASS/FAIL checks with explicit tolerances", PURPLE)

    rec_headers = ["Metric", "Population / Window", "SQL Total", "Python Total", "Excel Total", "Abs Diff (XL−SQL)", "% Diff", "Tolerance", "Status"]
    for j, h in enumerate(rec_headers, start=1):
        ws_rec.cell(4, j, h)
    style_header_row(ws_rec, 4, 1, 9, NAVY)

    excel_links = [
        ("='Revenue Analysis'!C33", FMT_BRL),
        ("='Revenue Analysis'!D33", FMT_BRL),
        ("='Revenue Analysis'!E33", FMT_BRL),
        ("='Revenue Analysis'!F33", FMT_INT),
        ("='Seller Category'!D11", FMT_BRL),
        ("='Customer Retention'!C6", FMT_INT),
        ("='Customer Retention'!C8", FMT_INT),
        ("='Customer Retention'!C9", FMT_PCT),
        ("='Customer Retention'!C11", FMT_PCT),
        ("='Delivery Satisfaction'!B10", FMT_PCT),
    ]
    for i, (xl_fml, fmt) in enumerate(excel_links):
        r = 5 + i
        src = 5 + i  # Data_Validation row
        ws_rec.cell(r, 1, f"=Data_Validation!A{src}")
        ws_rec.cell(r, 2, f"=Data_Validation!B{src}")
        ws_rec.cell(r, 3, f"=Data_Validation!C{src}").number_format = fmt
        ws_rec.cell(r, 4, f"=Data_Validation!D{src}").number_format = fmt
        ws_rec.cell(r, 5, xl_fml).number_format = fmt
        ws_rec.cell(r, 6, f"=ABS(E{r}-C{r})").number_format = "0.0000" if fmt == FMT_PCT else fmt
        ws_rec.cell(r, 7, f"=IFERROR(ABS(E{r}-C{r})/ABS(C{r}),0)").number_format = "0.000%"
        ws_rec.cell(r, 8, f"=Data_Validation!E{src}").number_format = "0.0000"
        ws_rec.cell(r, 9, f'=IF(AND(ABS(E{r}-C{r})<=H{r},ABS(D{r}-C{r})<=H{r}),"PASS","FAIL")').alignment = Alignment(horizontal="center")
        for j in range(1, 10):
            ws_rec.cell(r, j).border = BORDER_CELL
            ws_rec.cell(r, j).font = Font(name=FONT_NAME, size=9.5, bold=(j == 9))

    ws_rec.conditional_formatting.add("I5:I14", CellIsRule(operator="equal", formula=['"PASS"'], fill=FILL_PASS, font=Font(color=GREEN, bold=True)))
    ws_rec.conditional_formatting.add("I5:I14", CellIsRule(operator="equal", formula=['"FAIL"'], fill=FILL_FAIL, font=Font(color=CRIMSON, bold=True)))

    ws_rec.merge_cells("A16:I16")
    tot_rec = ws_rec.cell(16, 1, '=COUNTIF(I5:I14,"PASS")&" / "&COUNTA(I5:I14)&" Reconciliation Checks PASS (Recalculated automatically when opened in Microsoft Excel)"')
    tot_rec.font = Font(name=FONT_NAME, size=10.5, bold=True, color=NAVY)
    tot_rec.fill = FILL_SUBHDR
    tot_rec.alignment = Alignment(horizontal="center", vertical="center")
    ws_rec.row_dimensions[16].height = 26

    ws_rec.merge_cells("A18:I19")
    note_rec = ws_rec.cell(18, 1, "Note: Rounding tolerances of 0.0005 (0.05 pp) apply to percentage metrics rounded to 2 decimal places in SQL/Python exports. Financial totals use strict R$ 0.01 tolerance; integer counts use 0 tolerance. Note that openpyxl does not evaluate formula cached values — open this file in Microsoft Excel to compute live PASS/FAIL results.")
    note_rec.font = Font(name=FONT_NAME, size=8.5, italic=True, color=TEXT_MUTED)
    note_rec.alignment = Alignment(wrap_text=True, vertical="center")

    set_col_widths(ws_rec, {"A": 38, "B": 30, "C": 17, "D": 17, "E": 17, "F": 16, "G": 11, "H": 11, "I": 10})
    ws_rec.print_area = "A1:I20"

    # =========================================================================
    # SHEET 8: DATA DICTIONARY + INTERVIEWER GUIDE
    # =========================================================================
    setup_sheet(ws_dic, GRAY_DARK, hide_grid=False, freeze="A4")
    add_banner(ws_dic, 7, "KPI Data Dictionary & Interviewer Walkthrough Guide",
               "Definitions, formulas, populations, data sources, and analytical caveats for every dashboard & scenario metric", GRAY_DARK)

    dict_rows = [
        ("Merchandise Revenue", "Total item selling price excluding shipping/freight.", "SUM(fact_order_items.price)", "Delivered orders", "2017-01 to 2018-08", "PostgreSQL analytics.vw_monthly_performance", "NOT profit (no COGS/fees)."),
        ("Freight Revenue", "Total shipping fee billed to customers.", "SUM(fact_order_items.freight_value)", "Delivered orders", "2017-01 to 2018-08", "PostgreSQL analytics.vw_monthly_performance", "Does not equal actual carrier cost."),
        ("GMV (Price + Freight)", "Gross Merchandise Value combining item price & shipping.", "SUM(price + freight_value)", "Delivered orders", "2017-01 to 2018-08", "PostgreSQL analytics.vw_monthly_performance", "Distinct from payment_value & profit."),
        ("Payment Value", "Actual recorded customer payment amount (incl. voucher/card).", "SUM(fact_payments.payment_value)", "Delivered orders", "2017-01 to 2018-08", "PostgreSQL analytics.vw_monthly_performance", "Slightly differs from GMV on 303 orders."),
        ("Merchandise AOV", "Average item-only order value.", "Merchandise Rev / Delivered Orders", "Delivered orders", "2017-01 to 2018-08", "Formula on Revenue Analysis", "Sensitive to basket size & high-ticket items."),
        ("Unique Customers", "Deduplicated count of actual buyers.", "COUNT(DISTINCT customer_unique_id)", "Delivered orders", "All history (2016-09–2018-08)", "PostgreSQL analytics.vw_customer_metrics", "Never use customer_id (1:1 per order)."),
        ("Repeat Purchase Rate (Raw)", "Share of buyers with >=2 delivered orders (any gap).", "Repeat Buyers / Unique Buyers", "Delivered orders", "All history", "Formula on Customer Retention", "Includes <24h split-checkout orders."),
        ("Multi-Day Repeat Rate (>=24h)", "Share of buyers with >=2 delivered orders >=24h apart.", "Multi-Day Repeat / Unique Buyers", "Delivered orders", "All history", "Formula on Customer Retention", "24h is a sensitivity threshold, not session ID."),
        ("On-Time / Late Delivery %", "Share of valid delivered orders arriving <= vs > est. date.", "Count / Evaluated Delivered Orders", "Valid delivered (excl. 8 null & 23 bad)", "2017-01 to 2018-08", "PostgreSQL analytics.vw_delivery_performance", "Calendar-date comparison (::DATE)."),
        ("Average Review Score", "Mean 1–5 star rating submitted on order surveys.", "AVG(review_score)", "Reviewed delivered orders", "2017-01 to 2018-08", "PostgreSQL analytics.vw_review_performance", "83.6% of late reviews sent pre-delivery!"),
        ("Low-Rating Share (1–2★)", "Share of reviews rated 1 or 2 stars.", "Count(score<=2) / Total Reviews", "Reviewed delivered orders", "2017-01 to 2018-08", "SciPy / PostgreSQL", "Associational only — not proof of causation."),
        ("Scenario Outputs", "Illustrative opportunity sizes under user-edited assumptions.", "See Scenario Model formulas", "Eligible population", "Illustrative", "Scenario Model tab", "NOT forecasts, realized revenue, or profit."),
    ]
    dict_df = pd.DataFrame(dict_rows, columns=["KPI Name", "Business Definition", "Formula / Calculation", "Population", "Analysis Period", "Data Source", "Important Limitations"])
    write_df_as_table(ws_dic, dict_df, 4, 1, "tbl_data_dict")
    for rr in range(5, 5 + len(dict_df)):
        for cc in range(1, 8):
            ws_dic.cell(rr, cc).alignment = Alignment(wrap_text=True, vertical="center")
        ws_dic.row_dimensions[rr].height = 30

    add_section_hdr(ws_dic, 19, 1, 7, "How an Interviewer Should Explore This Workbook (2-Minute Tour)", STEEL)
    tour = [
        ("1. Executive Dashboard", "Start here for the 8 formula-linked KPI cards, 5 core charts, and headline executive takeaways."),
        ("2. Reconciliation", "Inspect the cross-layer SQL vs. Python vs. Excel audit proving zero join multiplication or data drift."),
        ("3. Delivery Satisfaction", "Review the primary investigation — Mann–Whitney U test, delay buckets, and the pre-delivery survey bias caveat."),
        ("4. Customer Retention", "See why customer_unique_id matters, compare raw (3.00%) vs. >=24h repeat (2.13%), and inspect the M1–M6 cohort heatmap."),
        ("5. Seller Category", "Try entering a seller ID in the interactive INDEX/MATCH box (default: top-5 risk seller 7c67e144...) to inspect dispatch SLA."),
        ("6. Scenario Model", "Change any blue-shaded assumption cell to explore Low/Base/High retention and delivery SLA scenarios dynamically."),
    ]
    for idx, (tab, desc) in enumerate(tour):
        r = 20 + idx
        ws_dic.cell(r, 1, tab).font = Font(name=FONT_NAME, size=9.5, bold=True, color=NAVY)
        ws_dic.merge_cells(start_row=r, start_column=2, end_row=r, end_column=7)
        ws_dic.cell(r, 2, desc).font = Font(name=FONT_NAME, size=9.5, color=TEXT_DARK)
        for cc in range(1, 8):
            ws_dic.cell(r, cc).border = BORDER_CELL
        ws_dic.row_dimensions[r].height = 22

    set_col_widths(ws_dic, {"A": 28, "B": 38, "C": 28, "D": 24, "E": 22, "F": 32, "G": 34})
    ws_dic.print_area = "A1:G26"

    # =========================================================================
    # SHEET 1: EXECUTIVE DASHBOARD (clean, formula-linked, executive visual!)
    # =========================================================================
    setup_sheet(ws_dash, NAVY, hide_grid=True)
    add_banner(ws_dash, 12, "E-COMMERCE GROWTH & CUSTOMER RETENTION — EXECUTIVE DASHBOARD",
               "Olist Brazilian Marketplace | Core Period: Jan 2017 – Aug 2018 (Delivered Orders) | Customer Retention: All Delivered History (n=93,358) | Currency: BRL (R$)", NAVY)

    # 8 KPI Cards (2 rows × 4 cards, cols 1-2, 4-5, 7-8, 10-11 with narrow spacer cols 3,6,9!)
    make_kpi_card(ws_dash, 4, 1, "MERCHANDISE REVENUE", "='Revenue Analysis'!C33", FMT_BRL_INT, "Price only (excl. freight) | Core 20 mos", NAVY)
    make_kpi_card(ws_dash, 4, 4, "GMV (PRICE + FREIGHT)", "='Revenue Analysis'!E33", FMT_BRL_INT, "Item price + shipping | NOT profit", STEEL)
    make_kpi_card(ws_dash, 4, 7, "DELIVERED ORDERS", "='Revenue Analysis'!F33", FMT_INT, "Core window (2017-01 to 2018-08)", TEAL)
    make_kpi_card(ws_dash, 4, 10, "UNIQUE CUSTOMERS", "='Customer Retention'!C6", FMT_INT, "customer_unique_id | All delivered", SLATE)

    ws_dash.row_dimensions[7].height = 8
    make_kpi_card(ws_dash, 8, 1, "MERCHANDISE AOV", "='Revenue Analysis'!H33", FMT_BRL, "Merch Rev / Delivered Orders", NAVY)
    make_kpi_card(ws_dash, 8, 4, "MULTI-DAY REPEAT RATE", "='Customer Retention'!C11", FMT_PCT, ">=24h gap (raw any-gap: 3.00%)", GREEN)
    make_kpi_card(ws_dash, 8, 7, "LATE DELIVERY RATE", "='Delivery Satisfaction'!B10", FMT_PCT, "Valid timelines (n=96,184)", CRIMSON)
    make_kpi_card(ws_dash, 8, 10, "AVG REVIEW SCORE", "='Delivery Satisfaction'!B14", FMT_STAR, "Core delivered orders (1–5★)", AMBER)
    for rr in (4, 8):
        ws_dash.row_dimensions[rr].height = 17
        ws_dash.row_dimensions[rr + 1].height = 28
        ws_dash.row_dimensions[rr + 2].height = 15
    ws_dash.row_dimensions[11].height = 10

    # --- 5 Dashboard Charts ---
    d_ch1 = LineChart()
    d_ch1.title = "Monthly Merchandise Revenue (R$)"
    d_ch1.y_axis.number_format = FMT_BRL_INT
    d_ch1.add_data(Reference(ws_rev, min_col=3, min_row=12, max_row=32), titles_from_data=True)
    d_ch1.set_categories(Reference(ws_rev, min_col=1, min_row=13, max_row=32))
    d_ch1.series[0].graphicalProperties.line.solidFill = NAVY
    d_ch1.series[0].graphicalProperties.line.width = 25000
    d_ch1.legend = None
    d_ch1.width = 16.0
    d_ch1.height = 8.4
    ws_dash.add_chart(d_ch1, "A12")

    d_ch2 = LineChart()
    d_ch2.title = "Monthly Delivered Orders"
    d_ch2.y_axis.number_format = FMT_INT
    d_ch2.add_data(Reference(ws_rev, min_col=6, min_row=12, max_row=32), titles_from_data=True)
    d_ch2.set_categories(Reference(ws_rev, min_col=1, min_row=13, max_row=32))
    d_ch2.series[0].graphicalProperties.line.solidFill = TEAL
    d_ch2.series[0].graphicalProperties.line.width = 25000
    d_ch2.legend = None
    d_ch2.width = 16.0
    d_ch2.height = 8.4
    ws_dash.add_chart(d_ch2, "G12")

    d_ch3 = BarChart()
    d_ch3.type = "bar"
    d_ch3.title = "Top 10 Categories by Revenue (R$)"
    d_ch3.x_axis.number_format = FMT_BRL_INT
    d_ch3.add_data(Reference(ws_dcat, min_col=4, min_row=4, max_row=14), titles_from_data=True)
    d_ch3.set_categories(Reference(ws_dcat, min_col=1, min_row=5, max_row=14))
    d_ch3.series[0].graphicalProperties.solidFill = STEEL
    d_ch3.legend = None
    d_ch3.width = 12.2
    d_ch3.height = 8.2
    ws_dash.add_chart(d_ch3, "A28")

    # Small clean helper block on right side of Data_Delivery? Actually reference Delivery Satisfaction B7:B8!
    d_ch4 = BarChart()
    d_ch4.type = "col"
    d_ch4.title = "On-Time vs. Late Orders"
    d_ch4.y_axis.number_format = FMT_INT
    d_ch4.add_data(Reference(ws_del, min_col=2, min_row=7, max_row=8), titles_from_data=False)
    d_ch4.set_categories(Reference(ws_del, min_col=1, min_row=7, max_row=8))
    d_ch4.series[0].graphicalProperties.solidFill = TEAL
    d_ch4.legend = None
    d_ch4.width = 9.2
    d_ch4.height = 8.2
    ws_dash.add_chart(d_ch4, "E28")

    d_ch5 = BarChart()
    d_ch5.type = "col"
    d_ch5.title = "Avg Review: On-Time vs. Late (All)"
    d_ch5.y_axis.scaling.min = 0
    d_ch5.y_axis.scaling.max = 5
    d_ch5.add_data(Reference(ws_del, min_col=7, max_col=8, min_row=7, max_row=7), from_rows=True, titles_from_data=False)
    d_ch5.set_categories(Reference(ws_del, min_col=7, max_col=8, min_row=5, max_row=5))
    d_ch5.series[0].graphicalProperties.solidFill = AMBER
    d_ch5.legend = None
    d_ch5.width = 10.6
    d_ch5.height = 8.2
    ws_dash.add_chart(d_ch5, "I28")

    # Key Verified Insights Strip (Rows 44-49)
    add_section_hdr(ws_dash, 44, 1, 12, "Key Verified Business Observations (SQL + Python Validated)", NAVY)
    insights = [
        "1. Delivery Delay & Satisfaction Cliff: Late orders average 2.27★ vs. 4.29★ on-time (Mann–Whitney U p < 1e-300, r_rb = -0.64). 1–2★ share jumps from 9.3% to 62.4% — note: 83.6% of late reviews were sent pre-delivery.",
        "2. Retention Reality Check: Only 3.00% (2,801) of unique delivered buyers repeat; excluding <24h-only repeats leaves 2.13% (1,991) true multi-day repeat buyers. M1–M6 cohort retention stays below 0.75%.",
        "3. High-Value One-Time Buyers Dominate: One-time buyers in the top spend quartile (23.2% of buyers) generate 57.84% of delivered merchandise revenue (R$ 7.65M). Median buyer spend is R$ 89.73 vs. mean R$ 141.62.",
        "4. Extreme Seller Concentration (Pareto): Top 5% of sellers (149 of 2,970) drive 53.06% of delivered merchandise revenue. Top-5 seller 7c67e144... has a 30.7% late-dispatch rate and 3.35★ avg review.",
        "5. Honest Limitations: Source data contains NO COGS/profit, NO discount codes, and NO clickstream funnel. Revenue metrics are strictly top-line; Scenario Model outputs are illustrative, not forecasts.",
    ]
    for i, text in enumerate(insights):
        r = 45 + i
        ws_dash.merge_cells(start_row=r, start_column=1, end_row=r, end_column=12)
        c = ws_dash.cell(r, 1, text)
        c.font = Font(name=FONT_NAME, size=9.2, color=TEXT_DARK)
        c.fill = FILL_LIGHT if i % 2 == 0 else FILL_WHITE
        c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
        for cc in range(1, 13):
            ws_dash.cell(r, cc).border = BORDER_CELL
        ws_dash.row_dimensions[r].height = 24

    set_col_widths(ws_dash, {
        "A": 14, "B": 14, "C": 2.5,
        "D": 14, "E": 14, "F": 2.5,
        "G": 14, "H": 14, "I": 2.5,
        "J": 14, "K": 14, "L": 4,
    })
    ws_dash.print_area = "A1:L49"

    wb.save(EXCEL_OUT)
    print(f"Workbook saved successfully: {EXCEL_OUT} ({EXCEL_OUT.stat().st_size:,} bytes)")
    return EXCEL_OUT


if __name__ == "__main__":
    build_workbook()
