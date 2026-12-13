from src.ui_theme import render_chart

from pathlib import Path
import json

import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px

from src.demand_forecasting import (
    generate_demand_forecast,
    calculate_forecast_summary
)


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "models"

STATUS_COLORS = {
    "No Historical Demand": "#64748B",
    "Projected Excess": "#E09B2D",
    "Potential Stockout": "#D9486E",
    "Below Safety Target": "#3B82F6",
    "Balanced Inventory": "#12A594"
}


# ==================================================
# CHART HELPER
# ==================================================

def show_chart(fig):

    fig.update_layout(
        margin=dict(l=20, r=20, t=55, b=20)
    )

    render_chart(
        fig,
        use_container_width=True
    )


# ==================================================
# LOAD HISTORICAL EVALUATION
# ==================================================

def load_forecast_metrics():

    path = MODEL_DIR / "forecast_metrics.json"

    if not path.exists():
        return None

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


# ==================================================
# ALTERNATIVE FORECAST METHODS
# ==================================================

def apply_forecast_method(
    df,
    method,
    horizon,
    safety_days
):

    result = generate_demand_forecast(
        df,
        horizon=horizon,
        safety_stock_days=safety_days
    )

    if method == "Weighted Moving Average":

        return result

    if method == "Simple 90-Day Average":

        result["forecast_30d"] = (
            result["sales_90d"] / 3
        )

    elif method == "Last 30-Day Demand":

        result["forecast_30d"] = (
            result["sales_30d"]
        )

    result["forecast_daily_demand"] = (
        result["forecast_30d"] / 30
    )

    result["forecast_60d"] = (
        result["forecast_30d"] * 2
    )

    result["forecast_90d"] = (
        result["forecast_30d"] * 3
    )

    result["forecast_demand"] = (
        result["forecast_daily_demand"]
        * horizon
    )

    result["projected_remaining_stock"] = (
        result["stock_on_hand"]
        - result["forecast_demand"]
    ).clip(lower=0)

    result["projected_shortage_units"] = (
        result["forecast_demand"]
        - result["stock_on_hand"]
    ).clip(lower=0)

    result["projected_remaining_value"] = (
        result["projected_remaining_stock"]
        * result["unit_cost"]
    )

    result["estimated_depletion_days"] = (
        result["stock_on_hand"]
        / result["forecast_daily_demand"].replace(
            0, np.nan
        )
    )

    result["forecast_safety_stock"] = (
        result["forecast_daily_demand"]
        * safety_days
    )

    result["forecast_target_stock"] = (
        result["forecast_demand"]
        + result["forecast_safety_stock"]
    )

    result["projected_excess_units"] = (
        result["stock_on_hand"]
        - result["forecast_target_stock"]
    ).clip(lower=0)

    result["projected_excess_value"] = (
        result["projected_excess_units"]
        * result["unit_cost"]
    )

    result["suggested_replenishment_units"] = (
        np.ceil(
            (
                result["forecast_target_stock"]
                - result["stock_on_hand"]
            ).clip(lower=0)
        )
    ).astype(int)

    result["forecast_status"] = np.select(
        [
            result["sales_90d"] == 0,

            result["forecast_30d"] == 0,

            result["projected_shortage_units"] > 0,

            (
                result["stock_on_hand"]
                < result["forecast_target_stock"]
            ),

            result["projected_excess_units"] > 0
        ],
        [
            "No Historical Demand",
            "Zero Forecast Demand",
            "Potential Stockout",
            "Below Safety Target",
            "Projected Excess"
        ],
        default="Balanced Inventory"
    )

    recommendations = {
        "No Historical Demand":
            "Investigate inactivity before replenishing.",

        "Zero Forecast Demand":
            "Review older sales history and demand changes.",

        "Potential Stockout":
            "Review replenishment and supplier lead time.",

        "Below Safety Target":
            "Review safety stock requirements.",

        "Projected Excess":
            "Evaluate redistribution or promotions.",

        "Balanced Inventory":
            "Continue monitoring inventory."
    }

    result["forecast_recommendation"] = (
        result["forecast_status"]
        .map(recommendations)
    )

    return result


# ==================================================
# MAIN FORECAST DASHBOARD
# ==================================================

def show_forecast_dashboard(
    df,
    custom_mode=False
):

    st.title("Demand Forecast Intelligence")

    st.caption(
        "Anticipate future inventory requirements "
        "using historical recorded sales."
    )

    if df.empty:

        st.warning(
            "No inventory records match your filters."
        )

        return

    if custom_mode:

        st.warning(
            "Forecasts use your uploaded inventory "
            "and sales history. Historical evaluation "
            "results belong to the demo dataset."
        )

    # ==============================================
    # FORECAST SETTINGS
    # ==============================================

    st.subheader("Forecast Configuration")

    a, b, c = st.columns(3)

    with a:

        horizon = st.radio(
            "Forecast Horizon",
            [30, 60, 90],
            format_func=lambda x: f"{x} Days",
            horizontal=True,
            key="forecast_horizon"
        )

    with b:

        method = st.selectbox(
            "Forecasting Method",
            [
                "Simple 90-Day Average",
                "Weighted Moving Average",
                "Last 30-Day Demand"
            ],
            index=0,
            key="forecast_method"
        )

    with c:

        safety_days = st.slider(
            "Safety Stock Days",
            min_value=0,
            max_value=30,
            value=7,
            key="forecast_safety_days"
        )

    st.caption(
        "The simple 90-day average is the default "
        "because it achieved the lowest historical "
        "forecast error among the three methods."
    )

    try:

        forecast = apply_forecast_method(
            df,
            method,
            horizon,
            safety_days
        )

    except ValueError as error:

        st.error(str(error))

        return

    forecast["forecast_method"] = method

    summary = calculate_forecast_summary(
        forecast
    )

    # ==============================================
    # EXECUTIVE FORECAST METRICS
    # ==============================================

    st.divider()

    st.subheader(
        f"{horizon}-Day Inventory Outlook"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Forecast Demand",
        f"{summary['forecast_demand']:,.2f}"
    )

    b.metric(
        "Projected Excess Units",
        f"{summary['projected_excess_units']:,.2f}"
    )

    c.metric(
        "Projected Excess Value",
        f"{summary['projected_excess_value']:,.2f}"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Potential Stockout Records",
        f"{summary['potential_stockout_records']:,}"
    )

    b.metric(
        "Suggested Replenishment",
        f"{summary['suggested_replenishment_units']:,}"
    )

    c.metric(
        "No Historical Demand",
        f"{summary['no_demand_records']:,}"
    )

    st.caption(
        "Forecast quantities are estimates and may "
        "be fractional. Monetary values use the "
        "source dataset's unspecified currency units."
    )

    st.divider()

    overview, product, evaluation, planning = st.tabs([
        "Forecast Overview",
        "Product Investigation",
        "Model Evaluation",
        "Inventory Planning"
    ])

    # ==============================================
    # TAB 1: FORECAST OVERVIEW
    # ==============================================

    with overview:

        st.subheader("Inventory Status Distribution")

        status = (
            forecast["forecast_status"]
            .value_counts()
            .rename_axis("Status")
            .reset_index(name="Records")
        )

        fig = px.pie(
            status,
            names="Status",
            values="Records",
            hole=0.55,
            color="Status",
            color_discrete_map=STATUS_COLORS,
            title="Projected Inventory Status"
        )

        show_chart(fig)

        st.subheader(
            "Historical and Projected Sales"
        )

        history = pd.DataFrame({
            "Period": [
                "61-90 Days Ago",
                "31-60 Days Ago",
                "Last 30 Days",
                "Next 30 Days",
                "Days 31-60 Ahead",
                "Days 61-90 Ahead"
            ],

            "Units": [
                forecast["demand_oldest_30d"].sum(),
                forecast["demand_previous_30d"].sum(),
                forecast["demand_recent_30d"].sum(),
                forecast["forecast_30d"].sum(),
                forecast["forecast_30d"].sum(),
                forecast["forecast_30d"].sum()
            ],

            "Type": [
                "Historical",
                "Historical",
                "Historical",
                "Forecast",
                "Forecast",
                "Forecast"
            ]
        })

        fig = px.bar(
            history,
            x="Period",
            y="Units",
            color="Type",
            text_auto=".1f",
            title="Historical Sales vs Future Estimates",
            color_discrete_map={
                "Historical": "#64748B",
                "Forecast": "#12A594"
            }
        )

        show_chart(fig)

        st.caption(
            "Future periods assume a constant "
            "estimated daily demand rate."
        )

        st.subheader(
            "Projected Excess Inventory by Store"
        )

        stores = (
            forecast.groupby(
                "store_id",
                as_index=False
            )["projected_excess_value"]
            .sum()
            .nlargest(
                15,
                "projected_excess_value"
            )
            .sort_values(
                "projected_excess_value"
            )
        )

        fig = px.bar(
            stores,
            x="projected_excess_value",
            y="store_id",
            orientation="h",
            title="Top 15 Stores by Projected Excess Cost",
            color_discrete_sequence=["#E09B2D"]
        )

        show_chart(fig)

        st.subheader("Demand Trend Distribution")

        trends = (
            forecast["forecast_demand_trend"]
            .value_counts()
            .rename_axis("Trend")
            .reset_index(name="Records")
        )

        fig = px.bar(
            trends,
            x="Trend",
            y="Records",
            color="Trend",
            title="Historical Demand Movement",
            text_auto=True
        )

        show_chart(fig)

    # ==============================================
    # TAB 2: PRODUCT INVESTIGATION
    # ==============================================

    with product:

        st.subheader("Product Demand Investigation")

        records = forecast.sort_values(
            "projected_excess_value",
            ascending=False
        ).reset_index(drop=True)

        query = st.text_input(
            "Search Product ID or Name",
            key="forecast_product_search"
        )

        if query:

            records = records[
                records["product_id"]
                .astype(str)
                .str.contains(
                    query,
                    case=False,
                    regex=False
                )
                |
                records["product_name"]
                .astype(str)
                .str.contains(
                    query,
                    case=False,
                    regex=False
                )
            ].reset_index(drop=True)

        if records.empty:

            st.info("No matching products.")

        else:

            index = st.selectbox(
                "Select Product and Store",
                records.index,
                format_func=lambda i: (
                    f"{records.loc[i, 'product_id']} | "
                    f"{records.loc[i, 'store_id']}"
                ),
                key="forecast_product_selection"
            )

            record = records.loc[index]

            st.subheader(
                str(record["product_name"])
            )

            st.caption(
                f"Product: {record['product_id']} | "
                f"Store: {record['store_id']}"
            )

            a, b, c = st.columns(3)

            a.metric(
                "Current Stock",
                f"{record['stock_on_hand']:,.0f}"
            )

            b.metric(
                f"{horizon}-Day Demand",
                f"{record['forecast_demand']:,.2f}"
            )

            c.metric(
                "Projected Remaining Stock",
                f"{record['projected_remaining_stock']:,.2f}"
            )

            a, b, c = st.columns(3)

            depletion = record[
                "estimated_depletion_days"
            ]

            a.metric(
                "Estimated Depletion",
                f"{depletion:,.1f} days"
                if pd.notna(depletion)
                else "Unknown"
            )

            b.metric(
                "Projected Excess Cost",
                f"{record['projected_excess_value']:,.2f}"
            )

            c.metric(
                "Suggested Replenishment",
                f"{record['suggested_replenishment_units']:,}"
            )

            history = pd.DataFrame({
                "Period": [
                    "61-90 Days Ago",
                    "31-60 Days Ago",
                    "Last 30 Days",
                    "Next 30 Days",
                    "Days 31-60 Ahead",
                    "Days 61-90 Ahead"
                ],

                "Units": [
                    record["demand_oldest_30d"],
                    record["demand_previous_30d"],
                    record["demand_recent_30d"],
                    record["forecast_30d"],
                    record["forecast_30d"],
                    record["forecast_30d"]
                ],

                "Type": [
                    "Historical",
                    "Historical",
                    "Historical",
                    "Forecast",
                    "Forecast",
                    "Forecast"
                ]
            })

            fig = px.bar(
                history,
                x="Period",
                y="Units",
                color="Type",
                text_auto=".2f",
                title="Product Sales and Forecast",
                color_discrete_map={
                    "Historical": "#64748B",
                    "Forecast": "#12A594"
                }
            )

            show_chart(fig)

            st.subheader(
                "Projected Stock Depletion"
            )

            days = np.arange(
                0,
                horizon + 1
            )

            remaining = np.maximum(
                0,
                record["stock_on_hand"]
                - days * record["forecast_daily_demand"]
            )

            depletion_data = pd.DataFrame({
                "Days Ahead": days,
                "Estimated Stock": remaining
            })

            fig = px.line(
                depletion_data,
                x="Days Ahead",
                y="Estimated Stock",
                title="Estimated Inventory Depletion",
                color_discrete_sequence=["#12A594"]
            )

            show_chart(fig)

            st.write(
                "**Forecast Status:**",
                record["forecast_status"]
            )

            st.write(
                "**Historical Demand Trend:**",
                record["forecast_demand_trend"]
            )

            st.info(
                record["forecast_recommendation"]
            )

    # ==============================================
    # TAB 3: MODEL EVALUATION
    # ==============================================

    with evaluation:

        st.subheader(
            "Historical Forecast Model Evaluation"
        )

        report = load_forecast_metrics()

        if report is None:

            st.warning(
                "Forecast evaluation file is missing. "
                "Run python -m src.demand_forecasting."
            )

        else:

            a, b, c = st.columns(3)

            a.metric(
                "Historical Observations",
                f"{report['backtest_records']:,}"
            )

            b.metric(
                "Backtest Snapshots",
                report["backtest_snapshots"]
            )

            c.metric(
                "Evaluated Horizon",
                f"{report['forecast_horizon_days']} Days"
            )

            comparison = (
                pd.DataFrame(report["results"])
                .T
                .reset_index()
                .rename(columns={"index": "Method"})
            )

            comparison["WAPE (%)"] = (
                comparison["wape"] * 100
            )

            comparison["Forecast Bias"] = (
                comparison["mean_forecast"]
                - comparison["mean_actual"]
            )

            best = comparison.loc[
                comparison["mae"].idxmin(),
                "Method"
            ]

            st.info(
                f"Lowest historical MAE: {best}"
            )

            fig = px.bar(
                comparison,
                x="Method",
                y=["mae", "rmse"],
                barmode="group",
                title="Forecast Error Comparison",
                color_discrete_sequence=[
                    "#12A594",
                    "#3B82F6"
                ]
            )

            show_chart(fig)

            fig = px.bar(
                comparison,
                x="Method",
                y="WAPE (%)",
                color="Method",
                text_auto=".2f",
                title="Weighted Absolute Percentage Error"
            )

            show_chart(fig)

            fig = px.bar(
                comparison,
                x="Method",
                y=[
                    "mean_actual",
                    "mean_forecast"
                ],
                barmode="group",
                title="Actual vs Estimated Mean Demand",
                color_discrete_sequence=[
                    "#64748B",
                    "#12A594"
                ]
            )

            show_chart(fig)

            st.dataframe(
                comparison[
                    [
                        "Method",
                        "mae",
                        "rmse",
                        "WAPE (%)",
                        "mean_actual",
                        "mean_forecast",
                        "Forecast Bias"
                    ]
                ],
                hide_index=True,
                use_container_width=True
            )

            st.warning(
                "Historical forecasting errors are high. "
                "These methods tend to underestimate "
                "recorded sales. Use forecasts as "
                "planning estimates, not guaranteed "
                "future demand."
            )

            st.caption(
                "The same historical backtest was used "
                "to compare methods and choose the "
                "dashboard default. Independent future "
                "validation is still required."
            )

    # ==============================================
    # TAB 4: INVENTORY PLANNING
    # ==============================================

    with planning:

        st.subheader(
            "Proactive Inventory Planning"
        )

        excess_tab, stockout_tab, reorder_tab = st.tabs([
            "Excess Inventory",
            "Stockout Watchlist",
            "Replenishment Plan"
        ])

        with excess_tab:

            excess = forecast[
                forecast["projected_excess_units"] > 0
            ].sort_values(
                "projected_excess_value",
                ascending=False
            )

            st.metric(
                "Projected Excess Inventory Cost",
                f"{excess['projected_excess_value'].sum():,.2f}"
            )

            st.dataframe(
                excess[
                    [
                        "product_id",
                        "product_name",
                        "store_id",
                        "stock_on_hand",
                        "forecast_demand",
                        "projected_excess_units",
                        "projected_excess_value",
                        "forecast_status"
                    ]
                ],
                hide_index=True,
                use_container_width=True
            )

            st.download_button(
                "Download Excess Inventory Report",
                excess.to_csv(index=False),
                file_name="projected_excess_inventory.csv",
                mime="text/csv",
                key="forecast_excess_download"
            )

        with stockout_tab:

            stockouts = forecast[
                forecast["forecast_status"]
                == "Potential Stockout"
            ].sort_values(
                "estimated_depletion_days"
            )

            a, b = st.columns(2)

            a.metric(
                "Potential Stockout Records",
                f"{len(stockouts):,}"
            )

            b.metric(
                "Projected Shortage Units",
                f"{stockouts['projected_shortage_units'].sum():,.2f}"
            )

            st.dataframe(
                stockouts[
                    [
                        "product_id",
                        "product_name",
                        "store_id",
                        "stock_on_hand",
                        "forecast_demand",
                        "estimated_depletion_days",
                        "projected_shortage_units"
                    ]
                ],
                hide_index=True,
                use_container_width=True
            )

            st.download_button(
                "Download Stockout Watchlist",
                stockouts.to_csv(index=False),
                file_name="stockout_watchlist.csv",
                mime="text/csv",
                key="forecast_stockout_download"
            )

        with reorder_tab:

            reorder = forecast[
                forecast["suggested_replenishment_units"]
                > 0
            ].sort_values(
                "suggested_replenishment_units",
                ascending=False
            ).copy()

            reorder["estimated_replenishment_cost"] = (
                reorder["suggested_replenishment_units"]
                * reorder["unit_cost"]
            )

            a, b, c = st.columns(3)

            a.metric(
                "Replenishment Records",
                f"{len(reorder):,}"
            )

            b.metric(
                "Suggested Units",
                f"{reorder['suggested_replenishment_units'].sum():,}"
            )

            c.metric(
                "Estimated Purchase Cost",
                f"{reorder['estimated_replenishment_cost'].sum():,.2f}"
            )

            st.dataframe(
                reorder[
                    [
                        "product_id",
                        "product_name",
                        "store_id",
                        "stock_on_hand",
                        "forecast_demand",
                        "forecast_safety_stock",
                        "suggested_replenishment_units",
                        "estimated_replenishment_cost"
                    ]
                ],
                hide_index=True,
                use_container_width=True
            )

            st.download_button(
                "Download Replenishment Plan",
                reorder.to_csv(index=False),
                file_name="replenishment_plan.csv",
                mime="text/csv",
                key="forecast_reorder_download"
            )

            st.caption(
                "Review existing purchase orders, "
                "planned transfers, supplier lead times "
                "and minimum order quantities before "
                "placing any orders."
            )

    # ==============================================
    # COMPLETE REPORT
    # ==============================================

    st.divider()

    st.download_button(
        "Download Complete Demand Forecast",
        forecast.to_csv(index=False),
        file_name=f"demand_forecast_{horizon}d.csv",
        mime="text/csv",
        key="forecast_complete_download"
    )

    st.info(
        "Forecasts assume constant estimated demand "
        "and no incoming inventory or completed "
        "transfers. Safety stock days are adjustable "
        "planning assumptions. Projected excess cost "
        "is not a confirmed financial loss. Products "
        "with zero current stock are not included "
        "in the existing inventory dataset."
    )
