from src.ui_theme import render_chart

import pandas as pd
import streamlit as st
import plotly.express as px

from src.early_warning import (
    generate_alerts,
    calculate_warning_summary
)


SEVERITY_COLORS = {
    "Critical": "#D9486E",
    "High": "#E8743B",
    "Medium": "#E09B2D",
    "Low": "#12A594"
}


def show_warning_dashboard(df):

    st.title("Early Warning Center")

    st.caption(
        "Proactive inventory monitoring, predictive "
        "risk detection and financial protection."
    )

    if df.empty:

        st.warning(
            "No inventory matches your filters."
        )

        return

    # ==========================================
    # CONFIGURABLE WARNING THRESHOLDS
    # ==========================================

    with st.expander(
        "Configure Warning Thresholds"
    ):

        a, b, c = st.columns(3)

        ai_threshold = a.slider(
            "AI Inactivity Threshold (%)",
            0, 100, 79,
            key="warning_ai"
        )

        decline_threshold = b.slider(
            "Demand Decline (%)",
            10, 100, 50,
            key="warning_decline"
        )

        coverage_threshold = c.slider(
            "Excess Coverage (Days)",
            30, 365, 90,
            key="warning_coverage"
        )

        a, b = st.columns(2)

        stockout_days = a.slider(
            "Stockout Warning (Days)",
            1, 30, 7,
            key="warning_stockout"
        )

        capital_threshold = b.number_input(
            "Financial Exposure Threshold",
            min_value=0.0,
            value=500.0,
            step=100.0,
            key="warning_capital"
        )

        st.caption(
            "Thresholds are configurable business "
            "rules, not guaranteed future outcomes."
        )

    try:

        alerts = generate_alerts(
            df,
            ai_threshold=ai_threshold,
            decline_threshold=decline_threshold,
            coverage_threshold=coverage_threshold,
            stockout_days=stockout_days,
            capital_threshold=capital_threshold
        )

    except ValueError as error:

        st.error(str(error))

        return

    summary = calculate_warning_summary(
        alerts
    )

    # ==========================================
    # KEY PERFORMANCE INDICATORS
    # ==========================================

    a, b, c, d = st.columns(4)

    a.metric(
        "Total Alerts",
        f"{summary['total_alerts']:,}"
    )

    b.metric(
        "Critical Alerts",
        f"{summary['critical_alerts']:,}"
    )

    c.metric(
        "High Priority Alerts",
        f"{summary['high_alerts']:,}"
    )

    d.metric(
        "Potential Stockouts",
        f"{summary['stockout_alerts']:,}"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Affected Inventory Records",
        f"{summary['affected_records']:,}"
    )

    b.metric(
        "Affected Stores",
        summary["affected_stores"]
    )

    c.metric(
        "Affected Capital at Risk",
        f"{summary['capital_at_risk']:,.2f}"
    )

    if alerts.empty:

        st.success(
            "No alerts were triggered by the "
            "current warning thresholds."
        )

        return

    if summary["critical_alerts"] > 0:

        st.error(
            f"{summary['critical_alerts']:,} critical "
            "alerts require management review."
        )

    else:

        st.info(
            "No critical alerts under the "
            "selected thresholds."
        )

    st.divider()

    overview, explorer, investigation, prevention = (
        st.tabs([
            "Warning Overview",
            "Alert Explorer",
            "Alert Investigation",
            "Prevention Strategy"
        ])
    )

    # ==========================================
    # TAB 1: WARNING OVERVIEW
    # ==========================================

    with overview:

        left, right = st.columns(2)

        with left:

            severity = (
                alerts["severity"]
                .value_counts()
                .rename_axis("Severity")
                .reset_index(name="Alerts")
            )

            fig = px.pie(
                severity,
                names="Severity",
                values="Alerts",
                hole=0.60,
                color="Severity",
                color_discrete_map=SEVERITY_COLORS,
                title="Alert Severity Distribution"
            )

            render_chart(
                fig,
                use_container_width=True
            )

        with right:

            types = (
                alerts["alert_type"]
                .value_counts()
                .rename_axis("Alert Type")
                .reset_index(name="Alerts")
            )

            fig = px.bar(
                types,
                x="Alerts",
                y="Alert Type",
                orientation="h",
                title="Warning Categories",
                color_discrete_sequence=["#12A594"]
            )

            fig.update_yaxes(
                categoryorder="total ascending"
            )

            render_chart(
                fig,
                use_container_width=True
            )

        st.subheader("Store Warning Intelligence")

        stores = (
            alerts.groupby(
                "store_id",
                as_index=False
            )
            .agg(
                alerts=("alert_id", "size"),
                affected_products=(
                    "product_id", "nunique"
                )
            )
            .nlargest(15, "alerts")
        )

        fig = px.bar(
            stores,
            x="store_id",
            y="alerts",
            color="alerts",
            color_continuous_scale="Blues",
            title="Top 15 Stores by Alert Volume"
        )

        render_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            stores,
            hide_index=True,
            use_container_width=True
        )

    # ==========================================
    # TAB 2: ALERT EXPLORER
    # ==========================================

    with explorer:

        st.subheader("Inventory Alert Explorer")

        selected_severity = st.multiselect(
            "Alert Severity",
            ["Critical", "High", "Medium", "Low"],
            default=[
                "Critical",
                "High",
                "Medium",
                "Low"
            ],
            key="warning_severity_filter"
        )

        available_types = sorted(
            alerts["alert_type"].unique()
        )

        selected_types = st.multiselect(
            "Alert Categories",
            available_types,
            default=available_types,
            key="warning_type_filter"
        )

        search = st.text_input(
            "Search Product ID, Name or Store",
            key="warning_search"
        )

        subset = alerts[
            alerts["severity"].isin(
                selected_severity
            )
            &
            alerts["alert_type"].isin(
                selected_types
            )
        ].copy()

        if search:

            mask = (
                subset["product_id"]
                .astype(str)
                .str.contains(
                    search,
                    case=False,
                    regex=False
                )
                |
                subset["product_name"]
                .astype(str)
                .str.contains(
                    search,
                    case=False,
                    regex=False
                )
                |
                subset["store_id"]
                .astype(str)
                .str.contains(
                    search,
                    case=False,
                    regex=False
                )
            )

            subset = subset[mask]

        st.write(
            f"Matching alerts: {len(subset):,}"
        )

        columns = [
            "severity",
            "alert_type",
            "product_id",
            "product_name",
            "store_id",
            "stock_on_hand",
            "capital_at_risk",
            "suggested_action"
        ]

        st.dataframe(
            subset[columns].round(2),
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "Download Filtered Alerts",
            subset.to_csv(index=False),
            file_name="filtered_inventory_alerts.csv",
            mime="text/csv",
            key="filtered_warning_download"
        )

    # ==========================================
    # TAB 3: ALERT INVESTIGATION
    # ==========================================

    with investigation:

        st.subheader("Investigate Priority Alerts")

        candidates = alerts.head(500)

        selected = st.selectbox(
            "Select Alert",
            candidates.index,
            format_func=lambda i: (
                f"{candidates.loc[i, 'severity']} | "
                f"{candidates.loc[i, 'product_id']} | "
                f"{candidates.loc[i, 'store_id']} | "
                f"{candidates.loc[i, 'alert_type']}"
            ),
            key="warning_investigation"
        )

        alert = candidates.loc[selected]

        st.subheader(
            str(alert["product_name"])
        )

        if alert["severity"] == "Critical":

            st.error(
                alert["alert_type"]
            )

        elif alert["severity"] == "High":

            st.warning(
                alert["alert_type"]
            )

        else:

            st.info(
                alert["alert_type"]
            )

        a, b, c = st.columns(3)

        a.metric(
            "Risk Score",
            f"{alert['risk_score']:.1f}/100"
        )

        b.metric(
            "Stock on Hand",
            f"{alert['stock_on_hand']:,.0f}"
        )

        c.metric(
            "Inventory Cost",
            f"{alert['capital_tied_up']:,.2f}"
        )

        st.write(
            "**Product ID:**",
            alert["product_id"]
        )

        st.write(
            "**Store:**",
            alert["store_id"]
        )

        st.write(
            "**Warning Explanation:**",
            alert["alert_reason"]
        )

        st.write(
            "**Suggested Response:**",
            alert["suggested_action"]
        )

        st.write(
            "**Existing Recommendation:**",
            alert["recommended_action"]
        )

        related = alerts[
            (
                alerts["product_id"]
                == alert["product_id"]
            )
            &
            (
                alerts["store_id"]
                == alert["store_id"]
            )
        ]

        st.subheader(
            "Related Warnings for This Inventory"
        )

        st.dataframe(
            related[
                [
                    "severity",
                    "alert_type",
                    "suggested_action"
                ]
            ],
            hide_index=True,
            use_container_width=True
        )

        st.caption(
            "The investigation selector displays "
            "the first 500 prioritized alerts. "
            "Use Alert Explorer for the complete list."
        )

    # ==========================================
    # TAB 4: PREVENTION STRATEGY
    # ==========================================

    with prevention:

        st.subheader(
            "Proactive Inventory Management"
        )

        strategies = [
            (
                "Potential Stockout",
                "Protect Product Availability",
                "Review supplier lead times, incoming "
                "orders and feasible store transfers."
            ),
            (
                "Rapid Demand Decline",
                "Respond to Changing Demand",
                "Investigate seasonality, pricing and "
                "changes in customer preferences."
            ),
            (
                "AI Inactivity Warning",
                "Prevent Future Dead Stock",
                "Review high-scoring products and "
                "consider reducing future orders."
            ),
            (
                "Excess Inventory Coverage",
                "Reduce Excess Investment",
                "Evaluate redistribution, smaller "
                "orders and controlled promotions."
            ),
            (
                "Prolonged Sales Inactivity",
                "Investigate Inactive Products",
                "Verify stock availability and "
                "evaluate suitable recovery options."
            ),
            (
                "High Financial Exposure",
                "Protect Working Capital",
                "Prioritize expensive at-risk "
                "inventory for management review."
            ),
            (
                "Inventory Verification Required",
                "Improve Data Reliability",
                "Verify inventory records before "
                "taking irreversible actions."
            )
        ]

        for alert_type, title, description in strategies:

            matching = alerts[
                alerts["alert_type"]
                == alert_type
            ]

            with st.expander(
                f"{title} - "
                f"{len(matching):,} Alerts"
            ):

                st.write(description)

                st.metric(
                    "Affected Inventory Cost",
                    f"{matching['capital_tied_up'].sum():,.2f}"
                )

                st.write(
                    f"**Affected stores:** "
                    f"{matching['store_id'].nunique()}"
                )

    st.divider()

    st.download_button(
        "Download Complete Early Warning Report",
        alerts.to_csv(index=False),
        file_name="early_warning_report.csv",
        mime="text/csv",
        key="complete_warning_download"
    )

    st.caption(
        "Alerts are recalculated from the active "
        "inventory snapshot and selected thresholds. "
        "Multiple alerts can refer to the same "
        "product-store record. Summary financial "
        "exposure is deduplicated to prevent "
        "double counting. Alerts do not represent "
        "confirmed financial losses."
    )
