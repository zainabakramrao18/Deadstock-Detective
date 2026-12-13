
import hashlib

import pandas as pd
import streamlit as st

from src.report_generator import (
    generate_pdf_report,
    generate_excel_report,
    prepare_report_data
)

from src.action_tracker import get_actions


def show_report_dashboard(
    df,
    metrics,
    dataset_id="demo"
):

    st.title("Professional Report Center")

    st.caption(
        "Transform inventory intelligence into "
        "shareable business reports."
    )

    if df.empty:

        st.warning(
            "Select inventory using the global filters."
        )

        return

    report = prepare_report_data(df)

    summary = report["summary"]

    a, b, c = st.columns(3)

    a.metric(
        "Inventory Records",
        f"{len(df):,}"
    )

    b.metric(
        "Inventory Value",
        f"{summary['total_inventory_value']:,.2f}"
    )

    c.metric(
        "Capital at Risk",
        f"{summary['capital_at_risk']:,.2f}"
    )

    st.divider()

    st.subheader("Report Configuration")

    company_name = st.text_input(
        "Company or Organization Name",
        value="Retail Inventory Analysis",
        max_chars=150
    )

    include_tracker = st.checkbox(
        "Include Action Tracker Results",
        value=False
    )

    include_model = st.checkbox(
        "Include ML Evaluation in Excel",
        value=True
    )

    tracked_actions = None

    if include_tracker:

        tracked_actions = get_actions(dataset_id)

        tracked_actions = tracked_actions[
            tracked_actions["store_id"].isin(
                df["store_id"].astype(str)
            )
        ].copy()

        keys = df[
            ["product_id", "store_id", "analysis_date"]
        ].astype(str).drop_duplicates()

        tracked_actions = tracked_actions.merge(
            keys,
            on=[
                "product_id",
                "store_id",
                "analysis_date"
            ],
            how="inner"
        )

    inventory_hash = hashlib.sha256(
        pd.util.hash_pandas_object(
            df, index=True
        ).values.tobytes()
    ).hexdigest()

    tracker_hash = ""

    if tracked_actions is not None:

        tracker_hash = hashlib.sha256(
            pd.util.hash_pandas_object(
                tracked_actions,
                index=True
            ).values.tobytes()
        ).hexdigest()

    signature = (
        dataset_id,
        inventory_hash,
        company_name,
        include_tracker,
        include_model,
        tracker_hash
    )

    st.info(
        "Reports use the currently selected "
        "inventory filters. Generated files remain "
        "in memory until downloaded."
    )

    pdf_tab, excel_tab, preview_tab = st.tabs([
        "Executive PDF",
        "Excel Intelligence Workbook",
        "Report Preview"
    ])

    # ==========================================
    # PDF REPORT
    # ==========================================

    with pdf_tab:

        st.subheader("Executive PDF Report")

        st.write(
            "A management-ready report containing "
            "financial exposure, inventory health, "
            "priority investigations and recovery "
            "recommendations."
        )

        st.markdown("""
**Report contents**

- Executive financial summary
- Inventory health distribution
- Highest exposure stores
- Division-level exposure
- Priority inventory investigations
- Recovery recommendations
- Cross-store transfer opportunities
- Optional operational action tracking
- Methodology and limitations
        """)

        if st.button(
            "Generate Executive PDF",
            type="primary",
            use_container_width=True
        ):

            try:

                with st.spinner(
                    "Preparing executive report..."
                ):

                    pdf = generate_pdf_report(
                        df=df,
                        company_name=company_name,
                        tracked_actions=tracked_actions
                    )

                    st.session_state[
                        "generated_pdf"
                    ] = (signature, pdf)

                st.success(
                    "PDF report generated successfully."
                )

            except Exception as error:

                st.error(
                    f"PDF generation failed: {error}"
                )

        result = st.session_state.get(
            "generated_pdf"
        )

        if result and result[0] == signature:

            st.download_button(
                "Download Executive PDF Report",
                data=result[1],
                file_name="deadstock_executive_report.pdf",
                mime="application/pdf",
                use_container_width=True
            )

    # ==========================================
    # EXCEL REPORT
    # ==========================================

    with excel_tab:

        st.subheader(
            "Inventory Intelligence Workbook"
        )

        st.write(
            "A formatted multi-sheet Excel workbook "
            "for detailed business analysis."
        )

        sheets = [
            "Executive Summary",
            "Risk Distribution",
            "Store Analysis",
            "Division Analysis",
            "Category Analysis",
            "Priority Inventory",
            "Action Recommendations",
            "Transfer Opportunities",
            "Complete Inventory",
            "Documentation"
        ]

        if include_tracker:
            sheets.append("Action Tracker")

        if include_model:
            sheets.append("ML Evaluation")

        st.metric(
            "Workbook Worksheets",
            len(sheets)
        )

        st.dataframe(
            pd.DataFrame({
                "Worksheet": sheets
            }),
            hide_index=True,
            use_container_width=True
        )

        st.caption(
            "Includes styled headers, risk-category "
            "highlighting, filters, frozen headers "
            "and formatted financial values."
        )

        if st.button(
            "Generate Excel Workbook",
            type="primary",
            use_container_width=True
        ):

            try:

                with st.spinner(
                    "Building formatted Excel workbook..."
                ):

                    excel = generate_excel_report(
                        df=df,
                        tracked_actions=tracked_actions,
                        model_metrics=(
                            metrics
                            if include_model
                            else None
                        )
                    )

                    st.session_state[
                        "generated_excel"
                    ] = (signature, excel)

                st.success(
                    "Excel workbook generated successfully."
                )

            except Exception as error:

                st.error(
                    f"Excel generation failed: {error}"
                )

        result = st.session_state.get(
            "generated_excel"
        )

        if result and result[0] == signature:

            st.download_button(
                "Download Excel Intelligence Workbook",
                data=result[1],
                file_name="deadstock_intelligence.xlsx",
                mime=(
                    "application/vnd.openxmlformats-"
                    "officedocument.spreadsheetml.sheet"
                ),
                use_container_width=True
            )

    # ==========================================
    # REPORT PREVIEW
    # ==========================================

    with preview_tab:

        st.subheader("Financial Summary")

        st.dataframe(
            pd.DataFrame([summary]),
            hide_index=True,
            use_container_width=True
        )

        st.subheader("Store-Level Financial Exposure")

        st.dataframe(
            report["stores"].sort_values(
                "capital_at_risk",
                ascending=False
            ),
            hide_index=True,
            use_container_width=True
        )

        st.subheader("Priority Inventory Records")

        st.dataframe(
            report["priority"].head(20)[[
                "product_id",
                "product_name",
                "store_id",
                "risk_category",
                "risk_score",
                "capital_tied_up",
                "recommended_action"
            ]],
            hide_index=True,
            use_container_width=True
        )

        st.subheader("Recovery Recommendations")

        st.dataframe(
            report["actions"],
            hide_index=True,
            use_container_width=True
        )

    st.divider()

    st.caption(
        "Reports contain decision-support estimates. "
        "Capital at risk is not realized loss. "
        "Review all recommendations before execution."
    )
