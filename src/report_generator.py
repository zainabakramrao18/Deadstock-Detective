
from io import BytesIO
from datetime import datetime, timezone
from xml.sax.saxutils import escape

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from openpyxl.styles import (
    Font,
    PatternFill,
    Alignment
)

from openpyxl.utils import get_column_letter

from src.financial_analysis import (
    calculate_financial_summary,
    group_financial_analysis
)


NAVY = "#142033"
TEAL = "#0D9488"
LIGHT = "#F1F5F9"


def money(value):
    return f"{float(value):,.2f}"


def prepare_report_data(df):

    if df.empty:
        raise ValueError("No inventory records to report.")

    summary = calculate_financial_summary(df)

    stores = group_financial_analysis(
        df, "store_id"
    )

    divisions = group_financial_analysis(
        df, "division"
    )

    categories = group_financial_analysis(
        df, "category"
    )

    risk = group_financial_analysis(
        df, "risk_category"
    )

    priority = df.sort_values(
        "priority_index",
        ascending=False
    )

    actions = (
        df.groupby(
            "recommended_action",
            as_index=False
        )
        .agg(
            records=("product_id", "size"),
            inventory_value=("capital_tied_up", "sum"),
            capital_at_risk=("capital_at_risk", "sum")
        )
        .sort_values(
            "capital_at_risk",
            ascending=False
        )
    )

    transfers = df[
        df["suggested_transfer_units"] > 0
    ].copy()

    return {
        "summary": summary,
        "stores": stores,
        "divisions": divisions,
        "categories": categories,
        "risk": risk,
        "priority": priority,
        "actions": actions,
        "transfers": transfers
    }


def safe_excel_data(df):

    result = df.copy()

    # Prevent uploaded text from becoming
    # executable spreadsheet formulas.

    def sanitize(value):

        if isinstance(value, str):

            if value.lstrip().startswith(
                ("=", "+", "-", "@")
            ):
                return "'" + value

            return value

        return value

    for column in result.columns:

        if (
            pd.api.types.is_object_dtype(result[column])
            or pd.api.types.is_string_dtype(result[column])
        ):

            result[column] = result[column].map(
                sanitize
            )

    return result


def generate_excel_report(
    df,
    tracked_actions=None,
    model_metrics=None,
    include_complete_inventory=True
):

    report = prepare_report_data(df)

    buffer = BytesIO()

    summary = pd.DataFrame([
        {
            "Metric": key.replace("_", " ").title(),
            "Value": value
        }
        for key, value in report["summary"].items()
    ])

    documentation = pd.DataFrame({

        "Field": [
            "Project",
            "Analysis Date",
            "Generated At UTC",
            "Inventory Records",
            "Monetary Units",
            "Risk Interpretation",
            "ML Interpretation",
            "Transfer Interpretation",
            "Action Tracker Interpretation"
        ],

        "Description": [
            "DeadStock Detective",
            str(df["analysis_date"].iloc[0]),
            datetime.now(timezone.utc).isoformat(),
            str(len(df)),
            "Source-dataset monetary units",
            "Flagged inventory cost, not realized loss",
            "Estimated 30-day sales inactivity score",
            "Candidate stock movements, not recovered cash",
            "Manually reported operational outcomes"
        ]

    })

    priority_columns = [
        "product_id",
        "product_name",
        "store_id",
        "risk_category",
        "risk_score",
        "stock_on_hand",
        "capital_tied_up",
        "capital_at_risk",
        "recommended_action",
        "recommendation_reason"
    ]

    transfer_columns = [
        "product_id",
        "product_name",
        "store_id",
        "target_store",
        "suggested_transfer_units",
        "transfer_inventory_value",
        "recommendation_reason"
    ]

    sheets = {

        "Executive Summary": summary,

        "Risk Distribution": report["risk"],

        "Store Analysis": report["stores"],

        "Division Analysis": report["divisions"],

        "Category Analysis": report["categories"],

        "Priority Inventory": report["priority"][
            priority_columns
        ],

        "Action Recommendations": report["actions"],

        "Transfer Opportunities": report["transfers"][
            transfer_columns
        ],

        "Documentation": documentation

    }

    if include_complete_inventory:
        sheets["Complete Inventory"] = df

    if tracked_actions is not None:

        sheets["Action Tracker"] = tracked_actions.drop(
            columns=["dataset_id"],
            errors="ignore"
        )

    if model_metrics is not None:

        metrics = model_metrics.get(
            "test_metrics", {}
        )

        sheets["ML Evaluation"] = pd.DataFrame([
            {
                "Metric": key,
                "Value": str(value)
            }
            for key, value in metrics.items()
        ])

    with pd.ExcelWriter(
        buffer,
        engine="openpyxl"
    ) as writer:

        for sheet_name, data in sheets.items():

            safe_excel_data(data).to_excel(
                writer,
                sheet_name=sheet_name,
                index=False
            )

        workbook = writer.book

        for worksheet in workbook.worksheets:

            worksheet.freeze_panes = "A2"

            worksheet.auto_filter.ref = (
                worksheet.dimensions
            )

            worksheet.sheet_view.showGridLines = False

            worksheet.row_dimensions[1].height = 28

            for cell in worksheet[1]:

                cell.fill = PatternFill(
                    "solid",
                    fgColor="142033"
                )

                cell.font = Font(
                    color="FFFFFF",
                    bold=True,
                    size=11
                )

                cell.alignment = Alignment(
                    vertical="center"
                )

            for column_index, column in enumerate(
                worksheet.iter_cols(),
                start=1
            ):

                header = str(column[0].value or "")

                sample = column[:300]

                width = max(
                    len(str(cell.value or ""))
                    for cell in sample
                )

                worksheet.column_dimensions[
                    get_column_letter(column_index)
                ].width = min(
                    max(width + 3, 14),
                    55
                )

                monetary = any(
                    term in header.lower()
                    for term in [
                        "value",
                        "capital",
                        "revenue",
                        "profit",
                        "cost",
                        "price"
                    ]
                )

                for cell in column[1:]:

                    if isinstance(
                        cell.value, (int, float)
                    ):

                        if monetary:

                            cell.number_format = (
                                "#,##0.00"
                            )

                        elif isinstance(
                            cell.value, float
                        ):

                            cell.number_format = (
                                "#,##0.00"
                            )

                    if cell.row % 2 == 0:

                        cell.fill = PatternFill(
                            "solid",
                            fgColor="F1F5F9"
                        )

                    if header == "risk_category":

                        risk_colors = {
                            "Potential Dead Stock": "FECACA",
                            "At Risk": "FED7AA",
                            "Slow Moving": "FEF08A",
                            "Healthy": "BBF7D0",
                            "Needs Review": "E2E8F0"
                        }

                        if cell.value in risk_colors:

                            cell.fill = PatternFill(
                                "solid",
                                fgColor=risk_colors[cell.value]
                            )

    buffer.seek(0)

    return buffer.getvalue()


def generate_pdf_report(
    df,
    company_name="Retail Inventory Analysis",
    tracked_actions=None
):

    report = prepare_report_data(df)

    summary = report["summary"]

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=42,
        bottomMargin=42
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=30,
        textColor=colors.HexColor(NAVY),
        alignment=TA_CENTER,
        spaceAfter=12
    ))

    styles.add(ParagraphStyle(
        name="ReportSubtitle",
        fontSize=11,
        leading=16,
        alignment=TA_CENTER,
        textColor=colors.HexColor(TEAL),
        spaceAfter=12
    ))

    styles.add(ParagraphStyle(
        name="ReportSection",
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=20,
        textColor=colors.HexColor(NAVY),
        spaceBefore=16,
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="ReportBody",
        fontSize=10,
        leading=15,
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="TableCell",
        fontSize=8,
        leading=11
    ))

    styles.add(ParagraphStyle(
        name="TableHeader",
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=colors.white
    ))

    story = []

    def paragraph(text):

        return Paragraph(
            escape(str(text)),
            styles["ReportBody"]
        )

    def section(text):

        story.append(
            Paragraph(
                escape(str(text)),
                styles["ReportSection"]
            )
        )

    def add_table(headers, rows, widths):

        table_data = [[

            Paragraph(
                escape(str(value)),
                styles["TableHeader"]
            )

            for value in headers

        ]]

        for row in rows:

            table_data.append([

                Paragraph(
                    escape(str(value)),
                    styles["TableCell"]
                )

                for value in row

            ])

        table = Table(
            table_data,
            colWidths=widths,
            repeatRows=1,
            hAlign="LEFT"
        )

        table.setStyle(TableStyle([

            (
                "BACKGROUND",
                (0, 0), (-1, 0),
                colors.HexColor(NAVY)
            ),

            (
                "ROWBACKGROUNDS",
                (0, 1), (-1, -1),
                [
                    colors.white,
                    colors.HexColor(LIGHT)
                ]
            ),

            (
                "VALIGN",
                (0, 0), (-1, -1),
                "TOP"
            ),

            (
                "TOPPADDING",
                (0, 0), (-1, -1),
                8
            ),

            (
                "BOTTOMPADDING",
                (0, 0), (-1, -1),
                8
            ),

            (
                "LINEBELOW",
                (0, 0), (-1, 0),
                2,
                colors.HexColor(TEAL)
            )

        ]))

        story.append(table)

        story.append(Spacer(1, 10))

    # ==========================================
    # REPORT HEADER
    # ==========================================

    story.append(Paragraph(
        "DeadStock Detective",
        styles["ReportTitle"]
    ))

    story.append(Paragraph(
        "Executive Inventory Intelligence Report",
        styles["ReportSubtitle"]
    ))

    story.append(paragraph(
        f"Prepared for: {company_name}"
    ))

    story.append(paragraph(
        f"Analysis date: {df['analysis_date'].iloc[0]}"
    ))

    story.append(paragraph(
        "Generated: "
        + datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M UTC"
        )
    ))

    # ==========================================
    # EXECUTIVE SUMMARY
    # ==========================================

    section("1. Executive Summary")

    story.append(paragraph(

        f"The selected inventory contains "
        f"{summary['total_records']:,} product-store "
        f"records across "
        f"{summary['total_stores']:,} stores. "
        f"The inventory risk engine has flagged "
        f"{summary['risk_percentage']:.1f}% "
        f"of inventory cost as financially exposed."

    ))

    add_table(
        ["Performance Indicator", "Value"],
        [
            [
                "Total Inventory Value",
                money(summary["total_inventory_value"])
            ],
            [
                "Capital at Risk",
                money(summary["capital_at_risk"])
            ],
            [
                "Risk Exposure",
                f"{summary['risk_percentage']:.2f}%"
            ],
            [
                "Unique Products",
                f"{summary['total_products']:,}"
            ],
            [
                "Retail Stores",
                summary["total_stores"]
            ],
            [
                "Total Inventory Units",
                f"{summary['total_units']:,.0f}"
            ],
            [
                "Potential Dead Stock Units",
                f"{summary['dead_stock_units']:,.0f}"
            ],
            [
                "Potential Dead Stock Value",
                money(summary["dead_stock_value"])
            ]
        ],
        [310, 200]
    )

    # ==========================================
    # INVENTORY HEALTH
    # ==========================================

    section("2. Inventory Health")

    rows = []

    for _, row in report["risk"].iterrows():

        rows.append([
            row["risk_category"],
            f"{row['product_store_records']:,}",
            money(row["inventory_value"]),
            money(row["capital_at_risk"])
        ])

    add_table(
        [
            "Risk Category",
            "Records",
            "Inventory Value",
            "Capital at Risk"
        ],
        rows,
        [165, 75, 135, 135]
    )

    # ==========================================
    # STORE EXPOSURE
    # ==========================================

    section("3. Highest Exposure Stores")

    stores = report["stores"].nlargest(
        10, "capital_at_risk"
    )

    rows = []

    for _, row in stores.iterrows():

        rows.append([
            row["store_id"],
            money(row["inventory_value"]),
            money(row["capital_at_risk"]),
            f"{row['risk_percentage']:.1f}%"
        ])

    add_table(
        [
            "Store",
            "Inventory Value",
            "Capital at Risk",
            "Risk Exposure"
        ],
        rows,
        [120, 140, 140, 110]
    )

    # ==========================================
    # DIVISION EXPOSURE
    # ==========================================

    section("4. Division-Level Exposure")

    rows = []

    for _, row in report["divisions"].iterrows():

        rows.append([
            row["division"],
            money(row["inventory_value"]),
            money(row["capital_at_risk"])
        ])

    add_table(
        [
            "Division",
            "Inventory Value",
            "Capital at Risk"
        ],
        rows,
        [210, 150, 150]
    )

    # ==========================================
    # PRIORITY INVESTIGATIONS
    # ==========================================

    section("5. Priority Inventory Investigations")

    rows = []

    for _, row in report["priority"].head(10).iterrows():

        rows.append([
            row["product_id"],
            row["store_id"],
            f"{row['risk_score']:.1f}",
            money(row["capital_tied_up"]),
            row["recommended_action"]
        ])

    add_table(
        [
            "Product ID",
            "Store",
            "Risk",
            "Inventory Cost",
            "Recommended Action"
        ],
        rows,
        [95, 75, 45, 105, 190]
    )

    # ==========================================
    # RECOVERY RECOMMENDATIONS
    # ==========================================

    section("6. Recommended Recovery Actions")

    rows = []

    for _, row in report["actions"].iterrows():

        rows.append([
            row["recommended_action"],
            f"{row['records']:,}",
            money(row["capital_at_risk"])
        ])

    add_table(
        [
            "Recommended Action",
            "Records",
            "Capital at Risk"
        ],
        rows,
        [280, 80, 150]
    )

    # ==========================================
    # TRANSFER OPPORTUNITIES
    # ==========================================

    section("7. Cross-Store Transfer Opportunities")

    transfers = report["transfers"]

    story.append(paragraph(
        f"Candidate transfers: {len(transfers):,}. "
        f"Suggested units: "
        f"{transfers['suggested_transfer_units'].sum():,.0f}. "
        f"Inventory cost eligible for redistribution: "
        f"{money(transfers['transfer_inventory_value'].sum())}."
    ))

    story.append(paragraph(
        "Stock transfers redistribute inventory. "
        "They do not directly generate revenue "
        "or release working capital."
    ))

    # ==========================================
    # OPERATIONAL TRACKING
    # ==========================================

    if tracked_actions is not None:

        section("8. Operational Action Tracking")

        completed = tracked_actions[
            tracked_actions["status"] == "Completed"
        ]

        add_table(
            ["Operational Indicator", "Value"],
            [
                [
                    "Tracked Actions",
                    len(tracked_actions)
                ],
                [
                    "Completed Actions",
                    len(completed)
                ],
                [
                    "Reported Sales Revenue",
                    money(completed["actual_revenue"].sum())
                ],
                [
                    "Reported Inventory Cost Released",
                    money(
                        completed[
                            "actual_capital_released"
                        ].sum()
                    )
                ]
            ],
            [310, 200]
        )

        story.append(paragraph(
            "Operational financial results are "
            "manually reported and not independently "
            "verified."
        ))

    # ==========================================
    # METHODOLOGY
    # ==========================================

    section("Methodology and Limitations")

    for note in [

        "Inventory classifications are generated "
        "using historical sales inactivity, stock "
        "coverage, demand trends and inventory "
        "record age.",

        "Capital at risk is flagged inventory cost, "
        "not an estimated or realized financial loss.",

        "Machine learning estimates the risk of "
        "no recorded sales over a 30-day horizon.",

        "Recommendations require managerial "
        "validation before implementation.",

        "All financial values use the monetary "
        "units of the source dataset."

    ]:

        story.append(paragraph(note))

    def footer(canvas, doc):

        canvas.saveState()

        canvas.setStrokeColor(
            colors.HexColor(TEAL)
        )

        canvas.line(
            36, 32,
            A4[0] - 36, 32
        )

        canvas.setFont("Helvetica", 8)

        canvas.setFillColor(
            colors.HexColor("#64748B")
        )

        canvas.drawString(
            36, 20,
            "DeadStock Detective | Inventory Intelligence"
        )

        canvas.drawRightString(
            A4[0] - 36,
            20,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    document.build(
        story,
        onFirstPage=footer,
        onLaterPages=footer
    )

    buffer.seek(0)

    return buffer.getvalue()
