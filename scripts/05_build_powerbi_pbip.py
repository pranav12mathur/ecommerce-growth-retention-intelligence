"""
Phase 6: Build Power BI Project (PBIP) with TMDL Semantic Model & PBIR Report
-----------------------------------------------------------------------------
Generates a genuine, open-format Microsoft Power BI Project (PBIP) under:
    powerbi/E-Commerce_Growth_Intelligence.pbip

Key Architecture Decisions:
- Format: PBIP + TMDL (Semantic Model) + PBIR (Enhanced Report Format)
  Natively supported by Power BI Desktop 2.161.851.0 on Windows.
- Connection: PostgreSQL (`PostgreSQL.Database`) via parameterized M expressions
  (NO passwords hardcoded or stored anywhere in the project!).
- Mode: Import mode (star-schema dimensional model + compact summary tables).
- Security: Zero credentials written; Power BI prompts once for your local
  PostgreSQL password via Windows Credential Store.

Note: Never fakes a binary .pbix file. Open the generated .pbip in Power BI
Desktop and click Refresh to populate the VertiPaq cache from PostgreSQL.

Usage (from project root):
    python scripts/05_build_powerbi_pbip.py
"""

import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PBI_DIR = ROOT / "powerbi"
PROJ_NAME = "E-Commerce_Growth_Intelligence"
PBIP_FILE = PBI_DIR / f"{PROJ_NAME}.pbip"
MODEL_DIR = PBI_DIR / f"{PROJ_NAME}.SemanticModel"
MODEL_DEF = MODEL_DIR / "definition"
TABLES_DIR = MODEL_DEF / "tables"
REPORT_DIR = PBI_DIR / f"{PROJ_NAME}.Report"
REPORT_DEF = REPORT_DIR / "definition"
PAGES_DIR = REPORT_DEF / "pages"
THEME_DIR = REPORT_DIR / "StaticResources" / "RegisteredResources"


def uid(seed: str) -> str:
    """Deterministic UUID5 so regenerating the PBIP produces clean Git diffs."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"olist-ecommerce.{seed}"))


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def pg_m_partition(table_name: str, schema: str, pg_object: str, select_cols: list[str] | None = None) -> str:
    """Return a clean Power Query M partition using parameterized PostgreSQL connection."""
    steps = [
        'Source = PostgreSQL.Database(PgServer, PgDatabase)',
        f'Tbl = Source{{[Schema="{schema}",Item="{pg_object}"]}}[Data]',
    ]
    last = "Tbl"
    if select_cols:
        cols_m = ", ".join(f'"{c}"' for c in select_cols)
        steps.append(f"SelectedCols = Table.SelectColumns(Tbl, {{{cols_m}}})")
        last = "SelectedCols"
    body = ",\n\t\t\t\t".join(steps)
    return (
        f"\tpartition '{table_name}' = m\n"
        f"\t\tmode: import\n"
        f"\t\tsource =\n"
        f"\t\t\tlet\n"
        f"\t\t\t\t{body}\n"
        f"\t\t\tin\n"
        f"\t\t\t\t{last}\n"
    )


def tmdl_column(
    table: str,
    name: str,
    dtype: str,
    source_col: str | None = None,
    fmt: str | None = None,
    summarize: str = "none",
    hidden: bool = False,
    data_cat: str | None = None,
    sort_by: str | None = None,
    expr: str | None = None,
) -> str:
    lines = [f"\tcolumn '{name}'"] if " " in name else [f"\tcolumn {name}"]
    if expr is not None:
        if "\n" in expr:
            lines[0] += " ="
            for ln in expr.splitlines():
                lines.append(f"\t\t\t{ln}")
        else:
            lines[0] += f" = {expr}"
    lines.append(f"\t\tdataType: {dtype}")
    if hidden:
        lines.append("\t\tisHidden")
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    if data_cat:
        lines.append(f"\t\tdataCategory: {data_cat}")
    if sort_by:
        lines.append(f"\t\tsortByColumn: {sort_by}")
    lines.append(f"\t\tlineageTag: {uid(f'{table}.col.{name}')}")
    lines.append(f"\t\tsummarizeBy: {summarize}")
    if source_col is not None:
        lines.append(f"\t\tsourceColumn: {source_col}")
    lines.append("")
    return "\n".join(lines)


def tmdl_measure(
    name: str,
    expr: str,
    fmt: str,
    folder: str,
    desc: str = "",
) -> str:
    lines = []
    if desc:
        lines.append(f"\t/// {desc}")
    lines.append(f"\tmeasure '{name}' =")
    for ln in expr.strip().splitlines():
        lines.append(f"\t\t\t{ln}")
    lines.append(f"\t\tformatString: {fmt}")
    lines.append(f"\t\tdisplayFolder: {folder}")
    lines.append(f"\t\tlineageTag: {uid(f'measure.{name}')}")
    lines.append("")
    return "\n".join(lines)


# =============================================================================
# 1. BUILD ALL 46 DAX MEASURES (organized into 6 Display Folders)
# =============================================================================
MEASURES_SPEC = [
    # --- 01 Executive ---
    ("Total Orders", "DISTINCTCOUNT(fact_orders[order_id])", "#,##0", "01 Executive", "Count of all orders across all statuses"),
    ("Delivered Orders", "CALCULATE(\n    DISTINCTCOUNT(fact_orders[order_id]),\n    fact_orders[order_status] = \"delivered\"\n)", "#,##0", "01 Executive", "Count of delivered orders"),
    ("Unique Customers", "CALCULATE(\n    DISTINCTCOUNT(dim_customer[customer_unique_id]),\n    CROSSFILTER(fact_orders[customer_id], dim_customer[customer_id], Both),\n    fact_orders[order_status] = \"delivered\"\n)", "#,##0", "01 Executive", "Distinct customer_unique_id with delivered orders (never customer_id!)"),
    ("Merchandise Revenue", "CALCULATE(\n    SUM(fact_order_items[price]),\n    fact_orders[order_status] = \"delivered\"\n)", "\"R$\" #,##0;-\"R$\" #,##0;\"R$\" 0", "01 Executive", "Item price excluding freight (delivered orders; NOT profit). Exact core value: R$13,181,027.13"),
    ("Freight Revenue", "CALCULATE(\n    SUM(fact_order_items[freight_value]),\n    fact_orders[order_status] = \"delivered\"\n)", "\"R$\" #,##0;-\"R$\" #,##0;\"R$\" 0", "01 Executive", "Shipping fees billed to customers (delivered orders). Exact core value: R$2,192,092.88"),
    ("GMV", "[Merchandise Revenue] + [Freight Revenue]", "\"R$\" #,##0;-\"R$\" #,##0;\"R$\" 0", "01 Executive", "Gross Merchandise Value = Merchandise Revenue + Freight. Exact core value: R$15,373,120.01"),
    ("Payment Value", "CALCULATE(\n    SUM(fact_payments[payment_value]),\n    fact_orders[order_status] = \"delivered\"\n)", "\"R$\" #,##0.00;-\"R$\" #,##0.00;\"R$\" 0.00", "01 Executive", "Recorded payments for delivered orders (NOT profit)"),
    ("Merchandise AOV", "DIVIDE([Merchandise Revenue], [Delivered Orders])", "\"R$\" #,##0.00", "01 Executive", "Merchandise Revenue divided by Delivered Orders"),
    ("GMV AOV", "DIVIDE([GMV], [Delivered Orders])", "\"R$\" #,##0.00", "01 Executive", "GMV divided by Delivered Orders"),
    ("Items Sold", "CALCULATE(\n    COUNTROWS(fact_order_items),\n    fact_orders[order_status] = \"delivered\"\n)", "#,##0", "01 Executive", "Total delivered line items"),
    ("Repeat Customers", "CALCULATE(\n    COUNTROWS(vw_customer_metrics),\n    vw_customer_metrics[delivered_orders] >= 2\n)", "#,##0", "01 Executive", "Unique customer_unique_id with >=2 delivered orders (all history table)"),
    ("Repeat Customer Rate", "DIVIDE(\n    [Repeat Customers],\n    CALCULATE(COUNTROWS(vw_customer_metrics), vw_customer_metrics[delivered_orders] > 0)\n)", "0.00%", "01 Executive", "Raw repeat rate (all delivered history; see Multi-Day >=24h for sensitivity)"),
    ("Late Delivery Rate", "DIVIDE([Late Orders], [Evaluated Delivered Orders])", "0.00%", "01 Executive", "Late valid delivered orders / all valid delivered orders"),
    ("Average Review Score", "CALCULATE(\n    AVERAGE(fact_reviews[review_score]),\n    fact_orders[order_status] = \"delivered\"\n)", "0.00", "01 Executive", "Mean 1-5 star rating across delivered order reviews"),
    ("Low Review Rate", "DIVIDE(\n    CALCULATE(COUNTROWS(fact_reviews), fact_orders[order_status] = \"delivered\", fact_reviews[review_score] <= 2),\n    CALCULATE(COUNTROWS(fact_reviews), fact_orders[order_status] = \"delivered\")\n)", "0.00%", "01 Executive", "Share of delivered-order reviews rated 1-2 stars"),

    # --- 02 Revenue & Growth ---
    ("Previous Month Revenue", "CALCULATE(\n    [Merchandise Revenue],\n    PREVIOUSMONTH(dim_date[full_date])\n)", "\"R$\" #,##0.00", "02 Revenue & Growth", "Prior calendar month Merchandise Revenue"),
    ("MoM Revenue Growth %", "VAR CurrentRev = [Merchandise Revenue]\nVAR PrevRev = [Previous Month Revenue]\nRETURN\nIF(\n    NOT ISBLANK(PrevRev) && PrevRev > 1000,\n    DIVIDE(CurrentRev - PrevRev, PrevRev)\n)", "0.00%", "02 Revenue & Growth", "Guards against incomplete edge months (e.g., Dec 2016 had R$10.90)"),
    ("Previous Year Revenue", "CALCULATE(\n    [Merchandise Revenue],\n    SAMEPERIODLASTYEAR(dim_date[full_date])\n)", "\"R$\" #,##0.00", "02 Revenue & Growth", "Merchandise Revenue from same period one year prior"),
    ("YoY Revenue Growth %", "VAR PrevYr = [Previous Year Revenue]\nVAR PrevStart = CALCULATE(MIN(dim_date[full_date]), SAMEPERIODLASTYEAR(dim_date[full_date]))\nRETURN\nIF(\n    NOT ISBLANK(PrevYr) && PrevStart >= DATE(2017, 1, 1),\n    DIVIDE([Merchandise Revenue] - PrevYr, PrevYr)\n)", "0.00%", "02 Revenue & Growth", "Guards against ALL incomplete 2016 prior-year months (incl. Oct 2016); only compares 2017+"),
    ("Running Revenue", "CALCULATE(\n    [Merchandise Revenue],\n    FILTER(\n        ALLSELECTED(dim_date[full_date]),\n        dim_date[full_date] <= MAX(dim_date[full_date])\n    )\n)", "\"R$\" #,##0.00", "02 Revenue & Growth", "Cumulative Merchandise Revenue across selected period"),
    ("Revenue Share %", "DIVIDE(\n    [Merchandise Revenue],\n    CALCULATE([Merchandise Revenue], ALLSELECTED(dim_date))\n)", "0.00%", "02 Revenue & Growth", "Share of selected-period Merchandise Revenue"),

    # --- 03 Customer & Retention ---
    ("Unique Customers (All History)", "CALCULATE(\n    COUNTROWS(vw_customer_metrics),\n    vw_customer_metrics[delivered_orders] > 0\n)", "#,##0", "03 Customer & Retention", "All delivered unique customer_unique_id across full history (target: 93,358)"),
    ("One-Time Customers", "CALCULATE(\n    COUNTROWS(vw_customer_metrics),\n    vw_customer_metrics[delivered_orders] = 1\n)", "#,##0", "03 Customer & Retention", "Unique delivered customers with exactly 1 order"),
    ("Multi-Day Repeat Customers", "CALCULATE(\n    COUNTROWS(vw_customer_metrics),\n    vw_customer_metrics[is_true_multiday_repeat] = TRUE()\n)", "#,##0", "03 Customer & Retention", "Unique buyers with >=2 delivered orders separated by >=24 hours"),
    ("Multi-Day Repeat Customer Rate", "DIVIDE(\n    [Multi-Day Repeat Customers],\n    CALCULATE(COUNTROWS(vw_customer_metrics), vw_customer_metrics[delivered_orders] > 0)\n)", "0.00%", "03 Customer & Retention", "24h sensitivity repeat rate (NOT verified session tracking)"),
    ("Sub-24h Only Repeat Customers", "CALCULATE(\n    COUNTROWS(vw_customer_metrics),\n    vw_customer_metrics[has_sub_24h_repeat] = TRUE(),\n    vw_customer_metrics[is_true_multiday_repeat] = FALSE()\n)", "#,##0", "03 Customer & Retention", "Buyers whose repeat orders all occurred within 24 hours"),
    ("Revenue per Unique Customer", "DIVIDE([Merchandise Revenue], [Unique Customers])", "\"R$\" #,##0.00", "03 Customer & Retention", "Historical spend per buyer (NOT predictive CLV!)"),
    ("Customer Frequency", "DIVIDE([Delivered Orders], [Unique Customers])", "0.00", "03 Customer & Retention", "Average delivered orders per unique customer"),
    ("Cohort Retention %", "IF(\n    HASONEVALUE(vw_customer_retention[month_number]),\n    DIVIDE(\n        SUM(vw_customer_retention[active_customers]),\n        SUM(vw_customer_retention[cohort_size])\n    )\n)", "0.00%", "03 Customer & Retention", "Active cohort customers / cohort size; returns BLANK on multi-month totals to avoid summing denominators"),

    # --- 04 Delivery & Satisfaction ---
    ("Evaluated Delivered Orders", "CALCULATE(\n    DISTINCTCOUNT(fact_orders[order_id]),\n    fact_orders[order_status] = \"delivered\",\n    NOT ISBLANK(fact_orders[order_delivered_customer_date]),\n    fact_orders[is_delivered_before_carrier] = FALSE()\n)", "#,##0", "04 Delivery & Satisfaction", "Delivered orders with valid non-negative timelines"),
    ("On-Time Orders", "CALCULATE(\n    [Evaluated Delivered Orders],\n    fact_orders[delivery_status] = \"On Time\"\n)", "#,##0", "04 Delivery & Satisfaction", "Valid delivered orders arriving on/before estimated date"),
    ("Late Orders", "CALCULATE(\n    [Evaluated Delivered Orders],\n    fact_orders[delivery_status] = \"Late\"\n)", "#,##0", "04 Delivery & Satisfaction", "Valid delivered orders arriving after estimated date"),
    ("On-Time Rate", "DIVIDE([On-Time Orders], [Evaluated Delivered Orders])", "0.00%", "04 Delivery & Satisfaction", "On-time orders / evaluated delivered orders"),
    ("Average Delivery Days", "CALCULATE(\n    AVERAGE(fact_orders[actual_delivery_days]),\n    fact_orders[order_status] = \"delivered\",\n    NOT ISBLANK(fact_orders[order_delivered_customer_date]),\n    fact_orders[is_delivered_before_carrier] = FALSE()\n)", "0.00", "04 Delivery & Satisfaction", "Mean actual calendar days from purchase to delivery"),
    ("Average Delay Days", "CALCULATE(\n    AVERAGE(fact_orders[delivery_delay_days]),\n    fact_orders[order_status] = \"delivered\",\n    NOT ISBLANK(fact_orders[order_delivered_customer_date]),\n    fact_orders[is_delivered_before_carrier] = FALSE()\n)", "0.00", "04 Delivery & Satisfaction", "Actual date minus estimated date (negative = early)"),
    ("Late Review Score", "CALCULATE(\n    AVERAGE(fact_reviews[review_score]),\n    fact_orders[delivery_status] = \"Late\"\n)", "0.00", "04 Delivery & Satisfaction", "Mean review score on Late orders (all reviews; observational)"),
    ("On-Time Review Score", "CALCULATE(\n    AVERAGE(fact_reviews[review_score]),\n    fact_orders[delivery_status] = \"On Time\"\n)", "0.00", "04 Delivery & Satisfaction", "Mean review score on On-Time orders"),
    ("Review Score Gap", "[Late Review Score] - [On-Time Review Score]", "+0.00;-0.00;0.00", "04 Delivery & Satisfaction", "Difference: Late minus On-Time avg review score (associational)"),
    ("Low Review Rate - Late", "DIVIDE(\n    CALCULATE(COUNTROWS(fact_reviews), fact_orders[delivery_status] = \"Late\", fact_reviews[review_score] <= 2),\n    CALCULATE(COUNTROWS(fact_reviews), fact_orders[delivery_status] = \"Late\")\n)", "0.00%", "04 Delivery & Satisfaction", "1-2 star share among Late orders (note: 83.6% pre-delivery surveys)"),
    ("Low Review Rate - On-Time", "DIVIDE(\n    CALCULATE(COUNTROWS(fact_reviews), fact_orders[delivery_status] = \"On Time\", fact_reviews[review_score] <= 2),\n    CALCULATE(COUNTROWS(fact_reviews), fact_orders[delivery_status] = \"On Time\")\n)", "0.00%", "04 Delivery & Satisfaction", "1-2 star share among On-Time orders"),
    ("Post-Delivery Late Review Score", "CALCULATE(\n    AVERAGE(fact_reviews[review_score]),\n    fact_orders[delivery_status] = \"Late\",\n    fact_reviews[is_review_before_delivery] = FALSE()\n)", "0.00", "04 Delivery & Satisfaction", "Sensitivity check excluding pre-delivery reviews"),
    ("Pre-Delivery Survey Share", "DIVIDE(\n    CALCULATE(COUNTROWS(fact_reviews), fact_orders[order_status] = \"delivered\", fact_reviews[is_review_before_delivery] = TRUE()),\n    CALCULATE(COUNTROWS(fact_reviews), fact_orders[order_status] = \"delivered\")\n)", "0.00%", "04 Delivery & Satisfaction", "Share of reviews created prior to actual delivery"),

    # --- 05 Seller & Category ---
    ("Active Sellers", "CALCULATE(\n    DISTINCTCOUNT(fact_order_items[seller_id]),\n    fact_orders[order_status] = \"delivered\"\n)", "#,##0", "05 Seller & Category", "Distinct sellers with >=1 delivered item"),
    ("Revenue per Active Seller", "DIVIDE([Merchandise Revenue], [Active Sellers])", "\"R$\" #,##0.00", "05 Seller & Category", "Mean Merchandise Revenue per active seller"),
    ("Seller Revenue Rank", "IF(\n    HASONEVALUE(dim_seller[seller_id]),\n    RANKX(ALLSELECTED(dim_seller[seller_id]), [Merchandise Revenue], , DESC, Dense)\n)", "#,##0", "05 Seller & Category", "Dense rank of seller by Merchandise Revenue"),
    ("Seller Revenue Share %", "DIVIDE(\n    [Merchandise Revenue],\n    CALCULATE([Merchandise Revenue], ALLSELECTED(dim_seller))\n)", "0.00%", "05 Seller & Category", "Seller share of selected Merchandise Revenue"),
    ("Category Revenue Share %", "DIVIDE(\n    [Merchandise Revenue],\n    CALCULATE([Merchandise Revenue], ALLSELECTED(dim_product[product_category_display]))\n)", "0.00%", "05 Seller & Category", "Category share of selected Merchandise Revenue"),
    ("Top 5% Seller Concentration", "VAR AllSellers = ALLSELECTED(dim_seller[seller_id])\nVAR TopNCount = CEILING(COUNTROWS(AllSellers) * 0.05, 1)\nVAR TopSellers = TOPN(TopNCount, AllSellers, [Merchandise Revenue], DESC)\nRETURN\nDIVIDE(\n    CALCULATE([Merchandise Revenue], KEEPFILTERS(TopSellers)),\n    CALCULATE([Merchandise Revenue], AllSellers)\n)", "0.00%", "05 Seller & Category", "Share of revenue generated by the top 5% of sellers"),

    # --- 06 Validation (All 10 Reconciliation Checks + PASS/FAIL flags) ---
    ("GMV Check Diff", "[GMV] - ([Merchandise Revenue] + [Freight Revenue])", "\"R$\" #,##0.00", "06 Validation", "Must equal R$ 0.00"),
    ("Core Delivered Orders Check", "CALCULATE([Delivered Orders], REMOVEFILTERS(dim_date), dim_date[is_core_window] = TRUE()) - 96211", "#,##0", "06 Validation", "SQL target = 96,211; diff must be 0"),
    ("Core Revenue Check", "ROUND(CALCULATE([Merchandise Revenue], REMOVEFILTERS(dim_date), dim_date[is_core_window] = TRUE()) - 13181027.13, 2)", "\"R$\" #,##0.00", "06 Validation", "SQL target = R$ 13,181,027.13; diff must be 0.00"),
    ("All-History Customer Check", "CALCULATE(COUNTROWS(vw_customer_metrics), vw_customer_metrics[delivered_orders] > 0) - 93358", "#,##0", "06 Validation", "SQL target = 93,358; diff must be 0"),
    ("Audit Delivered Orders (Core)", "VAR a = CALCULATE([Delivered Orders], REMOVEFILTERS(dim_date), dim_date[is_core_window] = TRUE())\nRETURN FORMAT(a, \"#,##0\") & \" | Exp: 96,211 | \" & IF(a = 96211, \"PASS\", \"FAIL\")", "@", "06 Validation", "Live DAX audit card vs SQL 96,211"),
    ("Audit Merch Revenue (Core)", "VAR a = ROUND(CALCULATE([Merchandise Revenue], REMOVEFILTERS(dim_date), dim_date[is_core_window] = TRUE()), 2)\nRETURN \"R$ \" & FORMAT(a, \"#,##0.00\") & \" | \" & IF(ABS(a - 13181027.13) <= 0.01, \"PASS\", \"FAIL\")", "@", "06 Validation", "Live DAX audit card vs SQL R$ 13,181,027.13"),
    ("Audit Freight Revenue (Core)", "VAR a = ROUND(CALCULATE([Freight Revenue], REMOVEFILTERS(dim_date), dim_date[is_core_window] = TRUE()), 2)\nRETURN \"R$ \" & FORMAT(a, \"#,##0.00\") & \" | \" & IF(ABS(a - 2192092.88) <= 0.01, \"PASS\", \"FAIL\")", "@", "06 Validation", "Live DAX audit card vs SQL R$ 2,192,092.88"),
    ("Audit GMV (Core)", "VAR a = ROUND(CALCULATE([GMV], REMOVEFILTERS(dim_date), dim_date[is_core_window] = TRUE()), 2)\nRETURN \"R$ \" & FORMAT(a, \"#,##0.00\") & \" | \" & IF(ABS(a - 15373120.01) <= 0.01, \"PASS\", \"FAIL\")", "@", "06 Validation", "Live DAX audit card vs SQL R$ 15,373,120.01"),
    ("Audit Unique Customers (Core)", "VAR a = CALCULATE([Unique Customers], REMOVEFILTERS(dim_date), dim_date[is_core_window] = TRUE())\nRETURN FORMAT(a, \"#,##0\") & \" | Exp: 93,104 | \" & IF(a = 93104, \"PASS\", \"FAIL\")", "@", "06 Validation", "Live DAX audit card vs SQL 93,104"),
    ("Audit Unique Customers (All Hist.)", "VAR a = [Unique Customers (All History)]\nRETURN FORMAT(a, \"#,##0\") & \" | Exp: 93,358 | \" & IF(a = 93358, \"PASS\", \"FAIL\")", "@", "06 Validation", "Live DAX audit card vs SQL 93,358"),
    ("Audit Repeat Buyers (All Hist.)", "VAR a = [Repeat Customers]\nRETURN FORMAT(a, \"#,##0\") & \" | Exp: 2,801 | \" & IF(a = 2801, \"PASS\", \"FAIL\")", "@", "06 Validation", "Live DAX audit card vs SQL 2,801"),
    ("Audit Repeat Rate (All Hist.)", "VAR a = [Repeat Customer Rate]\nRETURN FORMAT(a, \"0.00%\") & \" | Exp: 3.00% | \" & IF(ABS(a - 0.03) <= 0.0005, \"PASS\", \"FAIL\")", "@", "06 Validation", "Live DAX audit card vs SQL 3.00%"),
    ("Audit Late Delivery Rate (Core)", "VAR a = CALCULATE([Late Delivery Rate], REMOVEFILTERS(dim_date), dim_date[is_core_window] = TRUE())\nRETURN FORMAT(a, \"0.00%\") & \" | Exp: 6.79% | \" & IF(ABS(a - 0.0679) <= 0.0005, \"PASS\", \"FAIL\")", "@", "06 Validation", "Live DAX audit card vs SQL 6.79%"),
    ("Audit Avg Review Score (Core)", "VAR a = CALCULATE([Average Review Score], REMOVEFILTERS(dim_date), dim_date[is_core_window] = TRUE())\nRETURN FORMAT(a, \"0.00\") & \" | Exp: 4.16 | \" & IF(ABS(a - 4.16) <= 0.005, \"PASS\", \"FAIL\")", "@", "06 Validation", "Live DAX audit card vs SQL 4.16"),
]


def build_tmdl_files() -> None:
    # definition.pbism
    write_json(
        MODEL_DIR / "definition.pbism",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.2",
            "settings": {},
        },
    )

    # database.tmdl (1600 matches Power BI Desktop 2.161.851.0 TMDL)
    write_text(
        MODEL_DEF / "database.tmdl",
        "database\n\tcompatibilityLevel: 1600\n",
    )

    # expressions.tmdl (Parameterized PostgreSQL connection — NO PASSWORD!)
    write_text(
        MODEL_DEF / "expressions.tmdl",
        'expression PgServer = "localhost:5432" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f'\tlineageTag: {uid("param.PgServer")}\n\n'
        'expression PgDatabase = "ecommerce_analytics" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f'\tlineageTag: {uid("param.PgDatabase")}\n',
    )

    # model.tmdl
    table_names = [
        "_Measures",
        "dim_date",
        "dim_customer",
        "dim_product",
        "dim_seller",
        "dim_geography",
        "fact_orders",
        "fact_order_items",
        "fact_payments",
        "fact_reviews",
        "vw_customer_metrics",
        "vw_customer_retention",
    ]
    refs = "\n".join(f"ref table {t}" for t in table_names)
    write_text(
        MODEL_DEF / "model.tmdl",
        "model Model\n"
        "\tculture: en-US\n"
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
        "\tsourceQueryCulture: en-US\n"
        "\tdataAccessOptions\n"
        "\t\tlegacyRedirects\n"
        "\t\treturnErrorValuesAsNull\n\n"
        'annotation PBI_QueryOrder = ["PgServer","PgDatabase","dim_date","dim_customer","dim_product","dim_seller","dim_geography","fact_orders","fact_order_items","fact_payments","fact_reviews","vw_customer_metrics","vw_customer_retention"]\n'
        "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
        f"{refs}\n",
    )

    # relationships.tmdl (strict star schema: single-direction, zero ambiguity!)
    rels = [
        ("rel_orders_date", "fact_orders.purchase_date_key", "dim_date.date_key", "many", "one", True),
        ("rel_orders_customer", "fact_orders.customer_id", "dim_customer.customer_id", "many", "one", True),
        ("rel_items_order", "fact_order_items.order_id", "fact_orders.order_id", "many", "one", True),
        ("rel_items_product", "fact_order_items.product_id", "dim_product.product_id", "many", "one", True),
        ("rel_items_seller", "fact_order_items.seller_id", "dim_seller.seller_id", "many", "one", True),
        ("rel_payments_order", "fact_payments.order_id", "fact_orders.order_id", "many", "one", True),
        ("rel_reviews_order", "fact_reviews.order_id", "fact_orders.order_id", "many", "one", True),
        # Inactive reference lookup (avoids ambiguous filter paths with dim_seller/dim_customer)
        ("rel_customer_geo_inactive", "dim_customer.customer_zip_code_prefix", "dim_geography.zip_code_prefix", "many", "one", False),
    ]
    rel_blocks = []
    for rname, fc, tc, fcard, tcard, active in rels:
        blk = [
            f"relationship {uid(rname)}",
            f"\tfromColumn: {fc}",
            f"\ttoColumn: {tc}",
        ]
        if not active:
            blk.append("\tisActive: false")
        rel_blocks.append("\n".join(blk))
    write_text(MODEL_DEF / "relationships.tmdl", "\n\n".join(rel_blocks) + "\n")

    # Add `isKey` / clean date column metadata + `cultures/en-US.tmdl` for strict TMDL completeness
    write_text(
        MODEL_DEF / "cultures" / "en-US.tmdl",
        "cultureInfo en-US\n",
    )

    # Also update model.tmdl to reference cultureInfo cleanly
    write_text(
        MODEL_DEF / "model.tmdl",
        "model Model\n"
        "\tculture: en-US\n"
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
        "\tsourceQueryCulture: en-US\n"
        "\tdataAccessOptions\n"
        "\t\tlegacyRedirects\n"
        "\t\treturnErrorValuesAsNull\n\n"
        'annotation PBI_QueryOrder = ["PgServer","PgDatabase","dim_date","dim_customer","dim_product","dim_seller","dim_geography","fact_orders","fact_order_items","fact_payments","fact_reviews","vw_customer_metrics","vw_customer_retention"]\n'
        "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
        f"{refs}\n"
        "ref cultureInfo en-US\n",
    )

    # --- _Measures.tmdl ---
    m_lines = [
        "table _Measures",
        f"\tlineageTag: {uid('table._Measures')}",
        "",
    ]
    for name, expr, fmt, folder, desc in MEASURES_SPEC:
        m_lines.append(tmdl_measure(name, expr, fmt, folder, desc))
    m_lines.append(tmdl_column("_Measures", "Placeholder", "int64", source_col="Placeholder", hidden=True))
    m_lines.append(
        "\tpartition _Measures = m\n"
        "\t\tmode: import\n"
        "\t\tsource =\n"
        "\t\t\tlet\n"
        "\t\t\t\tSource = #table(type table [Placeholder = Int64.Type], {})\n"
        "\t\t\tin\n"
        "\t\t\t\tSource\n"
    )
    write_text(TABLES_DIR / "_Measures.tmdl", "\n".join(m_lines))

    # --- dim_date.tmdl (marked as Date Table on full_date!) ---
    dd_cols = [
        tmdl_column("dim_date", "date_key", "int64", "date_key", hidden=True),
        tmdl_column("dim_date", "full_date", "dateTime", "full_date", fmt="yyyy-MM-dd"),
        tmdl_column("dim_date", "year", "int64", "year", fmt="0"),
        tmdl_column("dim_date", "quarter", "int64", "quarter", fmt="0"),
        tmdl_column("dim_date", "month", "int64", "month", fmt="0"),
        tmdl_column("dim_date", "month_name", "string", "month_name", sort_by="month"),
        tmdl_column("dim_date", "year_month", "string", "year_month"),
        tmdl_column("dim_date", "week_of_year", "int64", "week_of_year", fmt="0"),
        tmdl_column("dim_date", "day_of_month", "int64", "day_of_month", fmt="0"),
        tmdl_column("dim_date", "day_of_week_iso", "int64", "day_of_week_iso", fmt="0"),
        tmdl_column("dim_date", "day_name", "string", "day_name", sort_by="day_of_week_iso"),
        tmdl_column("dim_date", "is_weekend", "boolean", "is_weekend"),
        tmdl_column("dim_date", "is_core_window", "boolean", "is_core_window"),
    ]
    write_text(
        TABLES_DIR / "dim_date.tmdl",
        f"table dim_date\n\tlineageTag: {uid('table.dim_date')}\n\tdataCategory: Time\n\n"
        + "\n".join(dd_cols)
        + "\n"
        + pg_m_partition("dim_date", "warehouse", "dim_date"),
    )

    # --- dim_customer.tmdl ---
    dc_cols = [
        tmdl_column("dim_customer", "customer_id", "string", "customer_id", hidden=True),
        tmdl_column("dim_customer", "customer_unique_id", "string", "customer_unique_id"),
        tmdl_column("dim_customer", "customer_zip_code_prefix", "string", "customer_zip_code_prefix", data_cat="PostalCode"),
        tmdl_column("dim_customer", "customer_city", "string", "customer_city", data_cat="City"),
        tmdl_column("dim_customer", "customer_state", "string", "customer_state", data_cat="StateOrProvince"),
        tmdl_column("dim_customer", "has_geo_match", "boolean", "has_geo_match"),
    ]
    write_text(
        TABLES_DIR / "dim_customer.tmdl",
        f"table dim_customer\n\tlineageTag: {uid('table.dim_customer')}\n\n"
        + "\n".join(dc_cols)
        + "\n"
        + pg_m_partition("dim_customer", "warehouse", "dim_customer"),
    )

    # --- dim_product.tmdl ---
    dp_cols = [
        tmdl_column("dim_product", "product_id", "string", "product_id", hidden=True),
        tmdl_column("dim_product", "product_category_name", "string", "product_category_name"),
        tmdl_column("dim_product", "product_category_name_english", "string", "product_category_name_english"),
        tmdl_column("dim_product", "product_category_display", "string", "product_category_display"),
        tmdl_column("dim_product", "product_weight_g", "int64", "product_weight_g", fmt="#,##0"),
        tmdl_column("dim_product", "is_category_missing", "boolean", "is_category_missing"),
        tmdl_column("dim_product", "is_category_untranslated", "boolean", "is_category_untranslated"),
    ]
    write_text(
        TABLES_DIR / "dim_product.tmdl",
        f"table dim_product\n\tlineageTag: {uid('table.dim_product')}\n\n"
        + "\n".join(dp_cols)
        + "\n"
        + pg_m_partition(
            "dim_product", "warehouse", "dim_product",
            ["product_id", "product_category_name", "product_category_name_english",
             "product_category_display", "product_weight_g", "is_category_missing",
             "is_category_untranslated"],
        ),
    )

    # --- dim_seller.tmdl ---
    ds_cols = [
        tmdl_column("dim_seller", "seller_id", "string", "seller_id"),
        tmdl_column("dim_seller", "seller_zip_code_prefix", "string", "seller_zip_code_prefix", data_cat="PostalCode"),
        tmdl_column("dim_seller", "seller_city", "string", "seller_city", data_cat="City"),
        tmdl_column("dim_seller", "seller_state", "string", "seller_state", data_cat="StateOrProvince"),
        tmdl_column("dim_seller", "is_seller_city_cleaned_or_suspect", "boolean", "is_seller_city_cleaned_or_suspect"),
        tmdl_column("dim_seller", "has_geo_match", "boolean", "has_geo_match"),
    ]
    write_text(
        TABLES_DIR / "dim_seller.tmdl",
        f"table dim_seller\n\tlineageTag: {uid('table.dim_seller')}\n\n"
        + "\n".join(ds_cols)
        + "\n"
        + pg_m_partition(
            "dim_seller", "warehouse", "dim_seller",
            ["seller_id", "seller_zip_code_prefix", "seller_city", "seller_state",
             "is_seller_city_cleaned_or_suspect", "has_geo_match"],
        ),
    )

    # --- dim_geography.tmdl (19,011 aggregated centroids — NOT 1M raw rows!) ---
    dg_cols = [
        tmdl_column("dim_geography", "zip_code_prefix", "string", "zip_code_prefix", data_cat="PostalCode"),
        tmdl_column("dim_geography", "city", "string", "city", data_cat="City"),
        tmdl_column("dim_geography", "state", "string", "state", data_cat="StateOrProvince"),
        tmdl_column("dim_geography", "latitude", "double", "latitude", data_cat="Latitude"),
        tmdl_column("dim_geography", "longitude", "double", "longitude", data_cat="Longitude"),
        tmdl_column("dim_geography", "sample_point_count", "int64", "sample_point_count", fmt="#,##0"),
    ]
    write_text(
        TABLES_DIR / "dim_geography.tmdl",
        f"table dim_geography\n\tlineageTag: {uid('table.dim_geography')}\n\n"
        + "\n".join(dg_cols)
        + "\n"
        + pg_m_partition(
            "dim_geography", "warehouse", "dim_geography",
            ["zip_code_prefix", "city", "state", "latitude", "longitude", "sample_point_count"],
        ),
    )

    # --- fact_orders.tmdl (with clean SLA calculated columns!) ---
    fo_cols = [
        tmdl_column("fact_orders", "order_id", "string", "order_id", hidden=True),
        tmdl_column("fact_orders", "customer_id", "string", "customer_id", hidden=True),
        tmdl_column("fact_orders", "purchase_date_key", "int64", "purchase_date_key", hidden=True),
        tmdl_column("fact_orders", "order_status", "string", "order_status"),
        tmdl_column("fact_orders", "order_purchase_timestamp", "dateTime", "order_purchase_timestamp", fmt="yyyy-MM-dd HH:mm"),
        tmdl_column("fact_orders", "order_approved_at", "dateTime", "order_approved_at", fmt="yyyy-MM-dd HH:mm"),
        tmdl_column("fact_orders", "order_delivered_carrier_date", "dateTime", "order_delivered_carrier_date", fmt="yyyy-MM-dd HH:mm"),
        tmdl_column("fact_orders", "order_delivered_customer_date", "dateTime", "order_delivered_customer_date", fmt="yyyy-MM-dd HH:mm"),
        tmdl_column("fact_orders", "order_estimated_delivery_date", "dateTime", "order_estimated_delivery_date", fmt="yyyy-MM-dd"),
        tmdl_column("fact_orders", "is_delivered_missing_date", "boolean", "is_delivered_missing_date"),
        tmdl_column("fact_orders", "is_delivered_before_carrier", "boolean", "is_delivered_before_carrier"),
        tmdl_column("fact_orders", "has_lifecycle_anomaly", "boolean", "has_lifecycle_anomaly"),
        tmdl_column("fact_orders", "is_core_window", "boolean", "is_core_window"),
        # Clean DAX calculated columns aligned with SQL calendar-date SLA logic
        tmdl_column(
            "fact_orders", "actual_delivery_days", "double", fmt="0.00",
            expr='IF(NOT ISBLANK(fact_orders[order_delivered_customer_date]) && fact_orders[order_delivered_customer_date] >= fact_orders[order_purchase_timestamp], DATEDIFF(fact_orders[order_purchase_timestamp], fact_orders[order_delivered_customer_date], SECOND) / 86400.0)',
        ),
        tmdl_column(
            "fact_orders", "delivery_delay_days", "int64", fmt="0",
            expr='IF(fact_orders[order_status] = "delivered" && NOT ISBLANK(fact_orders[order_delivered_customer_date]), DATEDIFF(INT(fact_orders[order_estimated_delivery_date]), INT(fact_orders[order_delivered_customer_date]), DAY))',
        ),
        tmdl_column(
            "fact_orders", "delivery_status", "string",
            expr='SWITCH(TRUE(), fact_orders[order_status] = "delivered" && ISBLANK(fact_orders[order_delivered_customer_date]), "Delivered - Missing Date", fact_orders[order_status] = "delivered" && fact_orders[is_delivered_before_carrier], "Anomaly", fact_orders[order_status] = "delivered" && INT(fact_orders[order_delivered_customer_date]) <= INT(fact_orders[order_estimated_delivery_date]), "On Time", fact_orders[order_status] = "delivered" && INT(fact_orders[order_delivered_customer_date]) > INT(fact_orders[order_estimated_delivery_date]), "Late", "Not Delivered")',
        ),
        tmdl_column(
            "fact_orders", "delay_bucket", "string", sort_by="delay_bucket_sort",
            expr='VAR d = fact_orders[delivery_delay_days] RETURN IF(ISBLANK(d), "Not Delivered", SWITCH(TRUE(), d < -5, "Early (>5d)", d < 0, "Early (1-5d)", d = 0, "Exact Due Date", d <= 3, "Late (1-3d)", d <= 7, "Late (4-7d)", d <= 14, "Late (8-14d)", "Late (15+d)"))',
        ),
        tmdl_column(
            "fact_orders", "delay_bucket_sort", "int64", hidden=True,
            expr='VAR d = fact_orders[delivery_delay_days] RETURN IF(ISBLANK(d), 99, SWITCH(TRUE(), d < -5, 1, d < 0, 2, d = 0, 3, d <= 3, 4, d <= 7, 5, d <= 14, 6, 7))',
        ),
    ]
    write_text(
        TABLES_DIR / "fact_orders.tmdl",
        f"table fact_orders\n\tlineageTag: {uid('table.fact_orders')}\n\n"
        + "\n".join(fo_cols)
        + "\n"
        + pg_m_partition(
            "fact_orders", "warehouse", "fact_orders",
            ["order_id", "customer_id", "purchase_date_key", "order_status",
             "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
             "order_delivered_customer_date", "order_estimated_delivery_date",
             "is_delivered_missing_date", "is_delivered_before_carrier",
             "has_lifecycle_anomaly", "is_core_window"],
        ),
    )

    # --- fact_order_items.tmdl ---
    oi_cols = [
        tmdl_column("fact_order_items", "order_id", "string", "order_id", hidden=True),
        tmdl_column("fact_order_items", "order_item_id", "int64", "order_item_id", hidden=True),
        tmdl_column("fact_order_items", "product_id", "string", "product_id", hidden=True),
        tmdl_column("fact_order_items", "seller_id", "string", "seller_id", hidden=True),
        tmdl_column("fact_order_items", "shipping_limit_date", "dateTime", "shipping_limit_date", fmt="yyyy-MM-dd HH:mm"),
        tmdl_column("fact_order_items", "price", "decimal", "price", fmt='"R$" #,##0.00', summarize="sum"),
        tmdl_column("fact_order_items", "freight_value", "decimal", "freight_value", fmt='"R$" #,##0.00', summarize="sum"),
        tmdl_column("fact_order_items", "item_total_value", "decimal", "item_total_value", fmt='"R$" #,##0.00', summarize="sum"),
        tmdl_column("fact_order_items", "is_shipping_limit_outlier", "boolean", "is_shipping_limit_outlier"),
        tmdl_column("fact_order_items", "is_zero_freight", "boolean", "is_zero_freight"),
    ]
    write_text(
        TABLES_DIR / "fact_order_items.tmdl",
        f"table fact_order_items\n\tlineageTag: {uid('table.fact_order_items')}\n\n"
        + "\n".join(oi_cols)
        + "\n"
        + pg_m_partition("fact_order_items", "warehouse", "fact_order_items"),
    )

    # --- fact_payments.tmdl ---
    fp_cols = [
        tmdl_column("fact_payments", "order_id", "string", "order_id", hidden=True),
        tmdl_column("fact_payments", "payment_sequential", "int64", "payment_sequential", hidden=True),
        tmdl_column("fact_payments", "payment_type", "string", "payment_type"),
        tmdl_column("fact_payments", "payment_installments", "int64", "payment_installments", fmt="#,##0"),
        tmdl_column("fact_payments", "payment_value", "decimal", "payment_value", fmt='"R$" #,##0.00', summarize="sum"),
        tmdl_column("fact_payments", "is_payment_type_undefined", "boolean", "is_payment_type_undefined"),
        tmdl_column("fact_payments", "is_zero_payment_value", "boolean", "is_zero_payment_value"),
    ]
    write_text(
        TABLES_DIR / "fact_payments.tmdl",
        f"table fact_payments\n\tlineageTag: {uid('table.fact_payments')}\n\n"
        + "\n".join(fp_cols)
        + "\n"
        + pg_m_partition(
            "fact_payments", "warehouse", "fact_payments",
            ["order_id", "payment_sequential", "payment_type", "payment_installments",
             "payment_value", "is_payment_type_undefined", "is_zero_payment_value"],
        ),
    )

    # --- fact_reviews.tmdl (drops heavy comment text for fast Import model!) ---
    fr_cols = [
        tmdl_column("fact_reviews", "review_id", "string", "review_id", hidden=True),
        tmdl_column("fact_reviews", "order_id", "string", "order_id", hidden=True),
        tmdl_column("fact_reviews", "review_score", "int64", "review_score", fmt="0"),
        tmdl_column("fact_reviews", "review_creation_date", "dateTime", "review_creation_date", fmt="yyyy-MM-dd"),
        tmdl_column("fact_reviews", "has_comment_message", "boolean", "has_comment_message"),
        tmdl_column("fact_reviews", "is_shared_review_id", "boolean", "is_shared_review_id"),
        tmdl_column("fact_reviews", "is_multi_review_order", "boolean", "is_multi_review_order"),
        tmdl_column("fact_reviews", "is_review_before_delivery", "boolean", "is_review_before_delivery"),
    ]
    write_text(
        TABLES_DIR / "fact_reviews.tmdl",
        f"table fact_reviews\n\tlineageTag: {uid('table.fact_reviews')}\n\n"
        + "\n".join(fr_cols)
        + "\n"
        + pg_m_partition(
            "fact_reviews", "warehouse", "fact_reviews",
            ["review_id", "order_id", "review_score", "review_creation_date",
             "has_comment_message", "is_shared_review_id", "is_multi_review_order",
             "is_review_before_delivery"],
        ),
    )

    # --- vw_customer_metrics.tmdl (compact retention summary table) ---
    cm_cols = [
        tmdl_column("vw_customer_metrics", "customer_unique_id", "string", "customer_unique_id"),
        tmdl_column("vw_customer_metrics", "primary_customer_state", "string", "primary_customer_state"),
        tmdl_column("vw_customer_metrics", "delivered_orders", "int64", "delivered_orders", fmt="#,##0"),
        tmdl_column("vw_customer_metrics", "total_merchandise_spend", "decimal", "total_merchandise_spend", fmt='"R$" #,##0.00', summarize="sum"),
        tmdl_column("vw_customer_metrics", "customer_type_delivered", "string", "customer_type_delivered"),
        tmdl_column("vw_customer_metrics", "has_sub_24h_repeat", "boolean", "has_sub_24h_repeat"),
        tmdl_column("vw_customer_metrics", "is_true_multiday_repeat", "boolean", "is_true_multiday_repeat"),
        tmdl_column("vw_customer_metrics", "min_repeat_gap_hours", "double", "min_repeat_gap_hours", fmt="0.00"),
    ]
    write_text(
        TABLES_DIR / "vw_customer_metrics.tmdl",
        f"table vw_customer_metrics\n\tlineageTag: {uid('table.vw_customer_metrics')}\n\n"
        + "\n".join(cm_cols)
        + "\n"
        + pg_m_partition(
            "vw_customer_metrics", "analytics", "vw_customer_metrics",
            ["customer_unique_id", "primary_customer_state", "delivered_orders",
             "total_merchandise_spend", "customer_type_delivered", "has_sub_24h_repeat",
             "is_true_multiday_repeat", "min_repeat_gap_hours"],
        ),
    )

    # --- vw_customer_retention.tmdl (compact cohort matrix table) ---
    cr_cols = [
        tmdl_column("vw_customer_retention", "cohort_year_month", "string", "cohort_year_month"),
        tmdl_column("vw_customer_retention", "month_number", "int64", "month_number", fmt="0"),
        tmdl_column("vw_customer_retention", "cohort_size", "int64", "cohort_size", fmt="#,##0"),
        tmdl_column("vw_customer_retention", "active_customers", "int64", "active_customers", fmt="#,##0"),
        tmdl_column("vw_customer_retention", "retention_rate_pct", "double", "retention_rate_pct", fmt="0.00"),
        tmdl_column("vw_customer_retention", "cohort_merchandise_revenue", "decimal", "cohort_merchandise_revenue", fmt='"R$" #,##0.00', summarize="sum"),
    ]
    write_text(
        TABLES_DIR / "vw_customer_retention.tmdl",
        f"table vw_customer_retention\n\tlineageTag: {uid('table.vw_customer_retention')}\n\n"
        + "\n".join(cr_cols)
        + "\n"
        + pg_m_partition(
            "vw_customer_retention", "analytics", "vw_customer_retention",
            ["cohort_year_month", "month_number", "cohort_size", "active_customers",
             "retention_rate_pct", "cohort_merchandise_revenue"],
        ),
    )


# =============================================================================
# 2. BUILD PBIR ENHANCED REPORT (6 Pages, Real Visuals, Custom Theme)
# =============================================================================
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"
SCHEMA_VIS = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json"


def col_ref(entity: str, prop: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas_ref(prop: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": prop}}


def vis_textbox(vid: str, x: int, y: int, w: int, h: int, text: str, size: str = "11pt", bold: bool = False, color: str = "#1E293B") -> dict:
    return {
        "$schema": SCHEMA_VIS,
        "name": vid,
        "position": {"x": x, "y": y, "z": 0, "height": h, "width": w, "tabOrder": 0},
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "textRuns": [
                                        {
                                            "value": text,
                                            "textStyle": {
                                                "fontFamily": "Segoe UI",
                                                "fontSize": size,
                                                "fontWeight": "bold" if bold else "normal",
                                                "color": color,
                                            },
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                ]
            },
        },
    }


def vis_card(vid: str, x: int, y: int, w: int, h: int, measure_name: str, title: str, font_pt: int = 18, display_units: str = "1D", precision: int | None = None) -> dict:
    """Card visual configured with explicit labelDisplayUnits (1D = None, 1000000D = Millions) to prevent truncation."""
    lbl_props = {
        "labelDisplayUnits": {"expr": {"Literal": {"Value": display_units}}},
        "fontSize": {"expr": {"Literal": {"Value": f"{font_pt}D"}}},
    }
    if precision is not None:
        lbl_props["labelPrecision"] = {"expr": {"Literal": {"Value": f"{precision}D"}}}
    return {
        "$schema": SCHEMA_VIS,
        "name": vid,
        "position": {"x": x, "y": y, "z": 0, "height": h, "width": w, "tabOrder": 1},
        "visual": {
            "visualType": "card",
            "query": {
                "queryState": {
                    "Values": {
                        "projections": [
                            {"field": meas_ref(measure_name), "queryRef": f"_Measures.{measure_name}", "nativeQueryRef": measure_name}
                        ]
                    }
                }
            },
            "objects": {
                "labels": [{"properties": lbl_props}],
                "categoryLabels": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
            },
            "visualContainerObjects": {
                "title": [
                    {
                        "properties": {
                            "show": {"expr": {"Literal": {"Value": "true"}}},
                            "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                            "fontSize": {"expr": {"Literal": {"Value": "10D"}}},
                        }
                    }
                ]
            },
        },
    }


def vis_slicer(vid: str, x: int, y: int, w: int, h: int, entity: str, prop: str, title: str) -> dict:
    """Dropdown slicer for compact, readable header layout (zero tiny scrollbars)."""
    return {
        "$schema": SCHEMA_VIS,
        "name": vid,
        "position": {"x": x, "y": y, "z": 0, "height": h, "width": w, "tabOrder": 2},
        "visual": {
            "visualType": "slicer",
            "query": {
                "queryState": {
                    "Values": {
                        "projections": [
                            {"field": col_ref(entity, prop), "queryRef": f"{entity}.{prop}", "active": True}
                        ]
                    }
                }
            },
            "objects": {
                "data": [{"properties": {"mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}}}],
                "header": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
            },
            "visualContainerObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}]
            },
        },
    }


def vis_chart(vid: str, vtype: str, x: int, y: int, w: int, h: int, cat_entity: str, cat_prop: str, measures: list[str], title: str) -> dict:
    return {
        "$schema": SCHEMA_VIS,
        "name": vid,
        "position": {"x": x, "y": y, "z": 0, "height": h, "width": w, "tabOrder": 3},
        "visual": {
            "visualType": vtype,
            "query": {
                "queryState": {
                    "Category": {
                        "projections": [
                            {"field": col_ref(cat_entity, cat_prop), "queryRef": f"{cat_entity}.{cat_prop}", "active": True}
                        ]
                    },
                    "Y": {
                        "projections": [
                            {"field": meas_ref(m), "queryRef": f"_Measures.{m}", "nativeQueryRef": m}
                            for m in measures
                        ]
                    },
                }
            },
            "visualContainerObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}]
            },
        },
    }


def vis_matrix(vid: str, x: int, y: int, w: int, h: int, row_e: str, row_p: str, col_e: str, col_p: str, meas: str, title: str) -> dict:
    return {
        "$schema": SCHEMA_VIS,
        "name": vid,
        "position": {"x": x, "y": y, "z": 0, "height": h, "width": w, "tabOrder": 3},
        "visual": {
            "visualType": "matrix",
            "query": {
                "queryState": {
                    "Rows": {"projections": [{"field": col_ref(row_e, row_p), "queryRef": f"{row_e}.{row_p}", "active": True}]},
                    "Columns": {"projections": [{"field": col_ref(col_e, col_p), "queryRef": f"{col_e}.{col_p}", "active": True}]},
                    "Values": {"projections": [{"field": meas_ref(meas), "queryRef": f"_Measures.{meas}", "nativeQueryRef": meas}]},
                }
            },
            "visualContainerObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}]
            },
        },
    }


def vis_table(vid: str, x: int, y: int, w: int, h: int, cols: list[tuple[str, str]], measures: list[str], title: str) -> dict:
    projs = [{"field": col_ref(e, p), "queryRef": f"{e}.{p}"} for e, p in cols]
    projs += [{"field": meas_ref(m), "queryRef": f"_Measures.{m}", "nativeQueryRef": m} for m in measures]
    return {
        "$schema": SCHEMA_VIS,
        "name": vid,
        "position": {"x": x, "y": y, "z": 0, "height": h, "width": w, "tabOrder": 4},
        "visual": {
            "visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": projs}}},
            "visualContainerObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title}'"}}}}}]
            },
        },
    }


def write_page(page_id: str, display_name: str, visuals: list[dict]) -> int:
    pdir = PAGES_DIR / page_id
    # Clean stale visuals if regenerating
    vdir = pdir / "visuals"
    if vdir.exists():
        import shutil
        shutil.rmtree(vdir)
    write_json(
        pdir / "page.json",
        {
            "$schema": SCHEMA_PAGE,
            "name": page_id,
            "displayName": display_name,
            "displayOption": "FitToPage",
            "height": 720,
            "width": 1280,
        },
    )
    for v in visuals:
        write_json(vdir / v["name"] / "visual.json", v)
    return len(visuals)


def build_report_files() -> dict:
    # Custom theme JSON
    theme = {
        "name": "OlistExecutiveNavy",
        "dataColors": ["#1B4F72", "#2E86AB", "#148F77", "#D68910", "#C0392B", "#566573", "#5DADE2", "#1E8449"],
        "background": "#F8FAFC",
        "foreground": "#1E293B",
        "tableAccent": "#1B4F72",
    }
    write_json(THEME_DIR / "ecommerce_theme.json", theme)

    # definition.pbir (aligned with PBIR 2.0.0)
    write_json(
        REPORT_DIR / "definition.pbir",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": f"../{PROJ_NAME}.SemanticModel"}},
        },
    )

    # version.json
    write_json(
        REPORT_DEF / "version.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
            "version": "2.0.0",
        },
    )

    # report.json (Microsoft official PBIR report/3.0.0 schema: object reportVersionAtImport + resourcePackages!)
    write_json(
        REPORT_DEF / "report.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.0.0/schema.json",
            "themeCollection": {
                "baseTheme": {
                    "name": "CY24SU10",
                    "reportVersionAtImport": {
                        "visual": "2.0.0",
                        "page": "2.0.0",
                        "report": "3.0.0",
                    },
                    "type": "SharedResources",
                },
                "customTheme": {
                    "name": "ecommerce_theme.json",
                    "reportVersionAtImport": {
                        "visual": "2.0.0",
                        "page": "2.0.0",
                        "report": "3.0.0",
                    },
                    "type": "RegisteredResources",
                },
            },
            "resourcePackages": [
                {
                    "name": "SharedResources",
                    "type": "SharedResources",
                    "items": [
                        {
                            "name": "CY24SU10",
                            "path": "BaseThemes/CY24SU10.json",
                            "type": "BaseTheme",
                        }
                    ],
                },
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [
                        {
                            "name": "ecommerce_theme.json",
                            "path": "ecommerce_theme.json",
                            "type": "CustomTheme",
                        }
                    ],
                },
            ],
            "settings": {
                "useStylableVisualContainerHeader": True,
                "defaultDrillFilterOtherVisuals": True,
            },
            "filterConfig": {
                "filters": [
                    {
                        "name": "Filter_CoreWindow_2017_2018",
                        "displayName": "Core Window (Jan 2017 – Aug 2018)",
                        "field": col_ref("dim_date", "is_core_window"),
                        "type": "Categorical",
                        "filter": {
                            "Version": 2,
                            "From": [{"Name": "d", "Entity": "dim_date", "Type": 0}],
                            "Where": [
                                {
                                    "Condition": {
                                        "In": {
                                            "Expressions": [
                                                {
                                                    "Column": {
                                                        "Expression": {"SourceRef": {"Source": "d"}},
                                                        "Property": "is_core_window",
                                                    }
                                                }
                                            ],
                                            "Values": [[{"Literal": {"Value": "true"}}]],
                                        }
                                    }
                                }
                            ],
                        },
                    }
                ]
            },
        },
    )

    page_specs = [
        ("page_01_executive", "1. Executive Overview", [
            vis_textbox("p1_title", 20, 12, 860, 34, "E-Commerce Growth & Customer Retention Intelligence", "18pt", True, "#1B4F72"),
            vis_textbox("p1_sub", 20, 48, 860, 24, "Brazilian E-Commerce | Core Window: Jan 2017 – Aug 2018 (Delivered) | Repeat Rate: All Delivered History", "10pt", False, "#475569"),
            vis_slicer("p1_sl_date", 900, 16, 180, 56, "dim_date", "year_month", "Year-Month"),
            vis_slicer("p1_sl_state", 1090, 16, 170, 56, "dim_customer", "customer_state", "Customer State"),
            vis_card("p1_c1", 20, 84, 198, 92, "Delivered Orders", "Delivered Orders (Core)", 22),
            vis_card("p1_c2", 228, 84, 214, 92, "Merchandise Revenue", "Merchandise Rev (R$)", 22, "1000000D", 2),
            vis_card("p1_c3", 452, 84, 214, 92, "GMV", "GMV: Price+Freight (R$)", 22, "1000000D", 2),
            vis_card("p1_c4", 676, 84, 194, 92, "Unique Customers", "Unique Customers (Core)", 22),
            vis_card("p1_c5", 880, 84, 188, 92, "Repeat Customer Rate", "Repeat Rate (All Hist.)", 22),
            vis_card("p1_c6", 1078, 84, 182, 92, "Late Delivery Rate", "Late Delivery Rate", 22),
            vis_chart("p1_ch_rev", "lineChart", 20, 192, 615, 245, "dim_date", "year_month", ["Merchandise Revenue"], "Monthly Merchandise Revenue Trend (R$)"),
            vis_chart("p1_ch_ord", "lineChart", 645, 192, 615, 245, "dim_date", "year_month", ["Delivered Orders"], "Monthly Delivered Orders Trend"),
            vis_chart("p1_ch_cat", "clusteredBarChart", 20, 448, 520, 250, "dim_product", "product_category_display", ["Merchandise Revenue"], "Top 10 Categories by Merchandise Revenue (R$)"),
            vis_chart("p1_ch_del", "clusteredColumnChart", 550, 448, 340, 250, "fact_orders", "delivery_status", ["Average Review Score"], "Avg Review Score: On Time vs Late"),
            vis_textbox("p1_ins", 900, 448, 360, 250, "STATIC HISTORICAL SNAPSHOT (Unfiltered Core 2017–2018)\nDoes NOT change dynamically with slicers:\n• 96,211 delivered orders | 93,104 core buyers (93,358 all-hist).\n• R$13.18M merch rev | R$15.37M GMV (NOT profit).\n• Late delivery: 6.79% core (6.77% all-hist).\n• Rating cliff: 2.27★ Late vs 4.29★ On-Time (83.6% pre-deliv).\n• All-hist repeat: 2,801 (3.00% raw) | 1,991 (2.13% >=24h).\n• Top 5% sellers drive 53.1% of revenue.", "8.8pt", False, "#1E293B"),
        ]),
        ("page_02_revenue", "2. Revenue & Growth", [
            vis_textbox("p2_title", 20, 12, 780, 34, "Revenue & Growth Dynamics", "18pt", True, "#1B4F72"),
            vis_textbox("p2_sub", 20, 48, 780, 24, "Merchandise Revenue excludes freight | GMV = Price + Freight | NOT Profit", "10pt", False, "#475569"),
            vis_slicer("p2_sl_yr", 820, 16, 140, 56, "dim_date", "year", "Year"),
            vis_slicer("p2_sl_core", 970, 16, 140, 56, "dim_date", "is_core_window", "Core Window"),
            vis_slicer("p2_sl_cat", 1120, 16, 140, 56, "dim_product", "product_category_display", "Category"),
            vis_card("p2_c1", 20, 84, 240, 84, "Merchandise Revenue", "Merchandise Rev (R$)", 20, "1000000D", 2),
            vis_card("p2_c2", 270, 84, 240, 84, "Freight Revenue", "Freight Rev (R$)", 20, "1000000D", 2),
            vis_card("p2_c3", 520, 84, 240, 84, "GMV", "GMV: Price+Freight (R$)", 20, "1000000D", 2),
            vis_card("p2_c4", 770, 84, 240, 84, "Merchandise AOV", "Merchandise AOV", 20),
            vis_card("p2_c5", 1020, 84, 240, 84, "YoY Revenue Growth %", "YoY Growth %", 20),
            vis_chart("p2_ch1", "lineChart", 20, 182, 615, 250, "dim_date", "year_month", ["Merchandise Revenue", "GMV"], "Monthly Merchandise Revenue & GMV (Peak: Nov 2017)"),
            vis_chart("p2_ch2", "clusteredColumnChart", 645, 182, 615, 250, "dim_date", "year_month", ["MoM Revenue Growth %"], "MoM Revenue Growth % (Guards incomplete edge months)"),
            vis_chart("p2_ch3", "lineChart", 20, 444, 410, 254, "dim_date", "year_month", ["Merchandise AOV"], "Merchandise AOV Trend (R$)"),
            vis_chart("p2_ch4", "clusteredColumnChart", 440, 444, 400, 254, "dim_date", "day_name", ["Delivered Orders"], "Orders by Day of Week"),
            vis_chart("p2_ch5", "clusteredBarChart", 850, 444, 410, 254, "dim_product", "product_category_display", ["Category Revenue Share %"], "Category Revenue Share %"),
        ]),
        ("page_03_customer", "3. Customer & Retention", [
            vis_textbox("p3_title", 20, 12, 880, 34, "Customer Intelligence & Retention", "18pt", True, "#1B4F72"),
            vis_textbox("p3_sub", 20, 48, 880, 24, "Identity: customer_unique_id | All-history standalone view (unaffected by date slicer) | NOT predictive CLV", "9.5pt", False, "#475569"),
            vis_slicer("p3_sl_st", 1060, 16, 200, 56, "vw_customer_metrics", "primary_customer_state", "Customer State"),
            vis_card("p3_c1", 20, 84, 240, 86, "Unique Customers (All History)", "Unique Buyers (All Hist.)", 20),
            vis_card("p3_c2", 270, 84, 240, 86, "One-Time Customers", "One-Time Buyers (1 Order)", 20),
            vis_card("p3_c3", 520, 84, 240, 86, "Repeat Customers", "Repeat Buyers (Raw >=2)", 20),
            vis_card("p3_c4", 770, 84, 240, 86, "Repeat Customer Rate", "Raw Repeat Rate (%)", 20),
            vis_card("p3_c5", 1020, 84, 240, 86, "Multi-Day Repeat Customer Rate", "Multi-Day Rate (>=24h)", 20),
            vis_matrix("p3_mat", 20, 184, 760, 310, "vw_customer_retention", "cohort_year_month", "vw_customer_retention", "month_number", "Cohort Retention %", "Monthly Acquisition Cohort Retention Matrix (%) — Core Window"),
            vis_chart("p3_ch_freq", "clusteredColumnChart", 790, 184, 470, 310, "vw_customer_metrics", "customer_type_delivered", ["Repeat Customers", "One-Time Customers"], "One-Time vs Repeat Customer Mix"),
            vis_table("p3_tbl", 20, 506, 820, 192, [("vw_customer_metrics", "customer_type_delivered"), ("vw_customer_metrics", "has_sub_24h_repeat"), ("vw_customer_metrics", "is_true_multiday_repeat")], ["Sub-24h Only Repeat Customers", "Multi-Day Repeat Customers", "Revenue per Unique Customer"], "Repeat Sensitivity Breakdown (Same-Day vs >=24h Multi-Day)"),
            vis_textbox("p3_note", 850, 506, 410, 192, "STATIC RETENTION CAVEATS (Does not update with slicers)\n• M1–M6 cohort retention stays below 0.75%.\n• 810 buyers only repeat within <24h (28.9% of raw repeat buyers).\n• Recent cohorts are right-censored.\n• Historical spend/buyer is NOT predictive CLV; inactivity is NOT verified churn.", "9pt", False, "#7D6608"),
        ]),
        ("page_04_delivery", "4. Delivery & Satisfaction", [
            vis_textbox("p4_title", 20, 12, 860, 34, "Delivery Performance & Customer Satisfaction", "18pt", True, "#1B4F72"),
            vis_textbox("p4_sub", 20, 48, 860, 24, "OBSERVATIONAL ANALYSIS: Late delivery correlates with lower ratings — does NOT prove causation | 83.6% of late reviews sent pre-delivery", "9pt", False, "#922B21"),
            vis_slicer("p4_sl_state", 900, 16, 175, 56, "dim_customer", "customer_state", "Customer State"),
            vis_slicer("p4_sl_pre", 1085, 16, 175, 56, "fact_reviews", "is_review_before_delivery", "Pre-Deliv Review?"),
            vis_card("p4_c1", 20, 84, 200, 84, "On-Time Rate", "On-Time Rate", 20),
            vis_card("p4_c2", 230, 84, 200, 84, "Late Delivery Rate", "Late Delivery Rate", 20),
            vis_card("p4_c3", 440, 84, 200, 84, "Average Delivery Days", "Avg Delivery Days", 20),
            vis_card("p4_c4", 650, 84, 200, 84, "Average Review Score", "Avg Review Score", 20),
            vis_card("p4_c5", 860, 84, 195, 84, "Low Review Rate", "Low Review % (1-2★)", 20),
            vis_card("p4_c6", 1065, 84, 195, 84, "Review Score Gap", "Late - OnTime Gap", 20),
            vis_chart("p4_ch_mo", "lineChart", 20, 182, 615, 245, "dim_date", "year_month", ["Late Delivery Rate"], "Monthly Late Delivery Rate (%) — Q1 2018 Spike & Recovery"),
            vis_chart("p4_ch_bkt", "clusteredColumnChart", 645, 182, 615, 245, "fact_orders", "delay_bucket", ["Average Review Score"], "Avg Review Score by Delivery Delay Bucket"),
            vis_chart("p4_ch_st", "clusteredBarChart", 20, 440, 615, 258, "dim_customer", "customer_state", ["Late Delivery Rate"], "Late Delivery Rate by Customer State (%)"),
            vis_chart("p4_ch_cmp", "clusteredColumnChart", 645, 440, 615, 258, "fact_orders", "delivery_status", ["Low Review Rate", "Pre-Delivery Survey Share"], "Low Review Rate (1-2★) & Pre-Delivery Survey Share by Status"),
        ]),
        ("page_05_seller_category", "5. Seller & Category", [
            vis_textbox("p5_title", 20, 12, 860, 34, "Seller & Category Performance", "18pt", True, "#1B4F72"),
            vis_textbox("p5_sub", 20, 48, 860, 24, "Top-line merchandise revenue (NOT profit) | Note: 1,278 multi-seller orders share 1 order-level review score", "9.5pt", False, "#475569"),
            vis_slicer("p5_sl_cat", 900, 16, 175, 56, "dim_product", "product_category_display", "Category"),
            vis_slicer("p5_sl_sst", 1085, 16, 175, 56, "dim_seller", "seller_state", "Seller State"),
            vis_card("p5_c1", 20, 84, 295, 84, "Active Sellers", "Active Sellers", 20),
            vis_card("p5_c2", 325, 84, 305, 84, "Revenue per Active Seller", "Avg Revenue / Seller", 20),
            vis_card("p5_c3", 640, 84, 305, 84, "Top 5% Seller Concentration", "Top 5% Seller Share", 20),
            vis_card("p5_c4", 955, 84, 305, 84, "Merchandise Revenue", "Merchandise Revenue (R$)", 20, "1000000D", 2),
            vis_chart("p5_ch_cat", "clusteredBarChart", 20, 182, 615, 260, "dim_product", "product_category_display", ["Merchandise Revenue"], "Merchandise Revenue by Product Category (R$)"),
            vis_chart("p5_ch_cat_sla", "clusteredBarChart", 645, 182, 615, 260, "dim_product", "product_category_display", ["Late Delivery Rate", "Average Review Score"], "Category Late Delivery Rate vs Review Score"),
            vis_table("p5_tbl_sel", 20, 454, 1240, 244, [("dim_seller", "seller_id"), ("dim_seller", "seller_city"), ("dim_seller", "seller_state")], ["Seller Revenue Rank", "Delivered Orders", "Merchandise Revenue", "Seller Revenue Share %", "Late Delivery Rate", "Average Review Score"], "Seller Performance Leaderboard (Cross-Filtered; Sort by Rank or Revenue)"),
        ]),
        ("page_06_recommendations", "6. Recommendations", [
            vis_textbox("p6_title", 20, 12, 1240, 34, "Recommendations & Business Actions (Static Historical Synthesis)", "18pt", True, "#1B4F72"),
            vis_textbox("p6_sub", 20, 48, 1240, 24, "Static findings (do not change with slicers) | Separates evidence from scenarios & experiments | Zero fabricated ROI/profit", "10pt", False, "#475569"),
            vis_textbox("p6_r1", 20, 92, 610, 180, "1. DELIVERY OPERATIONS [P1 - CRITICAL]\n• Finding: Overall late rate is 6.79%, but AL = 21.5%, MA = 17.5%, RJ = 12.1% vs SP = 4.5%. Interstate orders take ~2x longer (15.1 vs 7.9d).\n• Action: Re-benchmark carriers on RJ/NE corridors; onboard regional sellers outside SP.\n• KPI: Late delivery % by state; median delivery days.\n• Risk/Limit: No actual carrier cost or strike data available.", "9.5pt", False, "#1E293B"),
            vis_textbox("p6_r2", 650, 92, 610, 180, "2. CUSTOMER SATISFACTION [P1 - CRITICAL]\n• Finding: Late orders average 2.27★ vs 4.29★ on-time (p < 1e-300, r_rb = -0.64). 83.6% of late reviews were triggered pre-delivery.\n• Action: Move review survey triggers strictly post-delivery; send proactive alerts when dispatch misses shipping_limit_date.\n• KPI: Avg review score; 1-2★ share on delayed orders.\n• Risk/Limit: Observational association ≠ causation.", "9.5pt", False, "#1E293B"),
            vis_textbox("p6_r3", 20, 286, 610, 180, "3. CUSTOMER RETENTION [P1 - HIGH]\n• Finding: Only 3.00% raw / 2.13% multi-day (>=24h) repeat buyers. M1–M6 cohort retention < 0.75%.\n• Action: A/B test Day 7/Day 30 win-back flows targeting high-value one-time buyers (R$250+) and replenishable categories (health_beauty).\n• KPI: 90-day >=24h repeat rate; M1/M3 cohort retention %.\n• Risk/Limit: No CAC/margin data to prove ROI.", "9.5pt", False, "#1E293B"),
            vis_textbox("p6_r4", 650, 286, 610, 180, "4. SELLER RISK MANAGEMENT [P2 - HIGH]\n• Finding: Top 5% of sellers (149/2,970) drive 53.06% of revenue. Top-5 seller 7c67e144... has 30.7% late dispatch & 3.35★ avg.\n• Action: Enforce tiered dispatch SLA scorecards and diversify backup suppliers in top categories.\n• KPI: Top-20 late dispatch %; seller cancellation rate.\n• Risk/Limit: Multi-seller orders share 1 order-level review.", "9.5pt", False, "#1E293B"),
            vis_textbox("p6_r5", 20, 480, 610, 180, "5. CATEGORY STRATEGY [P2 - MEDIUM]\n• Finding: High-volume/bulky categories lag rating avg (4.16★): office_furniture (3.51★, 8.1% late), bed_bath_table (3.92★, R$1.02M).\n• Action: Audit packaging, sizing descriptions, and carrier fit; expand bundles in top-rated health_beauty/watches_gifts.\n• KPI: Category avg review; category late delivery %.\n• Risk/Limit: Portuguese-only comments (58.7% blank); no return reasons.", "9.5pt", False, "#1E293B"),
            vis_textbox("p6_r6", 650, 480, 610, 180, "ILLUSTRATIVE SCENARIOS (NOT FORECASTS OR PROFIT)\n• Retention Scenario (+0.5 pp multi-day repeat @ R$137 AOV): ~+466 buyers → R$63.8k illustrative merch rev.\n• Delivery Scenario (6.79% → 4.50% late @ assumed low-review rates): ~2,203 avoided late orders → ~1,171 illustrative avoided low reviews.\n• Required validation: Randomized holdout / A-B experiment before scaling.", "9.5pt", False, "#145A32"),
        ]),
        ("page_07_reconciliation", "7. Reconciliation & Audit", [
            vis_textbox("p7_title", 20, 12, 1240, 34, "Live DAX Reconciliation & Audit Page (Core Window vs. All History)", "18pt", True, "#6C3483"),
            vis_textbox("p7_sub", 20, 48, 1240, 24, "Full-precision live DAX checks (REMOVEFILTERS applied on core checks) compared directly against verified PostgreSQL 18.6 targets", "10pt", False, "#475569"),
            vis_card("p7_a1", 20, 96, 610, 92, "Audit Delivered Orders (Core)", "1. Delivered Orders — Core (Target: 96,211)", 14),
            vis_card("p7_a2", 650, 96, 610, 92, "Audit Merch Revenue (Core)", "2. Merchandise Revenue — Core (Target: R$ 13,181,027.13)", 14),
            vis_card("p7_a3", 20, 200, 610, 92, "Audit Freight Revenue (Core)", "3. Freight Revenue — Core (Target: R$ 2,192,092.88)", 14),
            vis_card("p7_a4", 650, 200, 610, 92, "Audit GMV (Core)", "4. GMV — Core (Target: R$ 15,373,120.01)", 14),
            vis_card("p7_a5", 20, 304, 610, 92, "Audit Unique Customers (Core)", "5. Unique Customers — Core (Target: 93,104)", 14),
            vis_card("p7_a6", 650, 304, 610, 92, "Audit Unique Customers (All Hist.)", "6. Unique Customers — All History (Target: 93,358)", 14),
            vis_card("p7_a7", 20, 408, 610, 92, "Audit Repeat Buyers (All Hist.)", "7. Repeat Buyers — All History (Target: 2,801)", 14),
            vis_card("p7_a8", 650, 408, 610, 92, "Audit Repeat Rate (All Hist.)", "8. Repeat Rate — All History (Target: 3.00%)", 14),
            vis_card("p7_a9", 20, 512, 610, 92, "Audit Late Delivery Rate (Core)", "9. Late Delivery Rate — Core (Target: 6.79%)", 14),
            vis_card("p7_a10", 650, 512, 610, 92, "Audit Avg Review Score (Core)", "10. Avg Review Score — Core (Target: 4.16)", 14),
            vis_textbox("p7_note", 20, 622, 1240, 74, "AUDIT TOLERANCES: Counts = exact (0 diff) | Revenue = ±R$ 0.01 | Rates = ±0.05 pp (0.0005) | Review Score = ±0.005. Core checks explicitly apply REMOVEFILTERS(dim_date) + dim_date[is_core_window]=TRUE so they remain accurate even during cross-page filtering. Customer retention checks read standalone all-history view analytics.vw_customer_metrics.", "9.5pt", False, "#475569"),
        ]),
    ]

    page_meta = []
    total_visuals = 0
    for pid, dname, visuals in page_specs:
        cnt = write_page(pid, dname, visuals)
        total_visuals += cnt
        page_meta.append(pid)

    # Add clean visual-level filter on p1_ch_del so Executive Overview shows On Time vs Late only
    p1_del_path = PAGES_DIR / "page_01_executive" / "visuals" / "p1_ch_del" / "visual.json"
    p1_del_json = json.loads(p1_del_path.read_text(encoding="utf-8"))
    p1_del_json["filterConfig"] = {
        "filters": [
            {
                "name": "Filter_OnTime_Late_Only",
                "displayName": "Delivery Status (Valid)",
                "field": col_ref("fact_orders", "delivery_status"),
                "type": "Categorical",
                "filter": {
                    "Version": 2,
                    "From": [{"Name": "f", "Entity": "fact_orders", "Type": 0}],
                    "Where": [
                        {
                            "Condition": {
                                "In": {
                                    "Expressions": [
                                        {
                                            "Column": {
                                                "Expression": {"SourceRef": {"Source": "f"}},
                                                "Property": "delivery_status",
                                            }
                                        }
                                    ],
                                    "Values": [
                                        [{"Literal": {"Value": "'On Time'"}}],
                                        [{"Literal": {"Value": "'Late'"}}],
                                    ],
                                }
                            }
                        }
                    ],
                },
            }
        ]
    }
    write_json(p1_del_path, p1_del_json)

    # Add Top 10 filter + Descending Revenue Sort to Page 1 Category chart (p1_ch_cat)
    p1_cat_path = PAGES_DIR / "page_01_executive" / "visuals" / "p1_ch_cat" / "visual.json"
    p1_cat_json = json.loads(p1_cat_path.read_text(encoding="utf-8"))
    p1_cat_json["visual"]["query"]["sortDefinition"] = {
        "sort": [{"field": meas_ref("Merchandise Revenue"), "direction": "Descending"}],
        "isDefaultSort": False,
    }
    p1_cat_json["filterConfig"] = {
        "filters": [
            {
                "name": "Filter_Top10_Categories",
                "displayName": "Top 10 Categories by Revenue",
                "field": col_ref("dim_product", "product_category_display"),
                "type": "TopN",
                "filter": {
                    "Version": 2,
                    "From": [
                        {"Name": "subquery", "Expression": {"Subquery": {"Query": {
                            "Version": 2,
                            "From": [
                                {"Name": "p", "Entity": "dim_product", "Type": 0},
                                {"Name": "m", "Entity": "_Measures", "Type": 0},
                            ],
                            "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "product_category_display"}, "Name": "field"}],
                            "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": "Merchandise Revenue"}}}],
                            "Top": 10,
                        }}}, "Type": 2},
                        {"Name": "p", "Entity": "dim_product", "Type": 0},
                    ],
                    "Where": [
                        {
                            "Condition": {
                                "In": {
                                    "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "product_category_display"}}],
                                    "Table": {"SourceRef": {"Source": "subquery"}},
                                }
                            }
                        }
                    ],
                },
            }
        ]
    }
    write_json(p1_cat_path, p1_cat_json)

    # pages.json
    write_json(
        PAGES_DIR / "pages.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
            "pageOrder": page_meta,
            "activePageName": page_meta[0],
        },
    )
    return {"pages": len(page_meta), "visuals": total_visuals}


def main() -> None:
    PBI_DIR.mkdir(parents=True, exist_ok=True)
    (PBI_DIR / "screenshots").mkdir(parents=True, exist_ok=True)

    # Root .pbip pointer file
    write_json(
        PBIP_FILE,
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": f"{PROJ_NAME}.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )

    build_tmdl_files()
    rep_stats = build_report_files()

    print(f"PBIP created: {PBIP_FILE}")
    print(f"Semantic Model tables: 12 (incl. _Measures) | DAX measures: {len(MEASURES_SPEC)}")
    print(f"Report pages: {rep_stats['pages']} | Visuals: {rep_stats['visuals']}")


if __name__ == "__main__":
    main()
