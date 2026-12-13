from src.ui_theme import render_chart

import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px

from src.inventory_segmentation import (
    segment_inventory,
    calculate_segment_summary,
    STRATEGIES
)


SEGMENTS = [
    "AX", "AY", "AZ",
    "BX", "BY", "BZ",
    "CX", "CY", "CZ"
]


def show_segmentation_dashboard(df):

    st.title("Inventory Segmentation Intelligence")

    st.caption(
        "Prioritize inventory using financial "
        "importance and historical demand variability."
    )

    if df.empty:

        st.warning(
            "No inventory records match your filters."
        )

        return

    try:

        segmented = segment_inventory(df)

    except ValueError as error:

        st.error(str(error))

        return

    summary = calculate_segment_summary(
        segmented
    )

    st.info(
        "ABC uses estimated 90-day sales value. "
        "XYZ measures demand variability across "
        "three historical 30-day periods."
    )

    # ==========================================
    # KEY METRICS
    # ==========================================

    a, b, c = st.columns(3)

    a.metric(
        "Inventory Records",
        f"{len(segmented):,}"
    )

    b.metric(
        "Active Segments",
        segmented["inventory_segment"].nunique()
    )

    c.metric(
        "Total Inventory Cost",
        f"{segmented['capital_tied_up'].sum():,.2f}"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Class A Products",
        f"{segmented.loc[segmented['abc_class'] == 'A', 'product_id'].nunique():,}"
    )

    b.metric(
        "Class Z Records",
        f"{(segmented['xyz_class'] == 'Z').sum():,}"
    )

    c.metric(
        "Capital at Risk",
        f"{segmented['capital_at_risk'].sum():,.2f}"
    )

    st.divider()

    overview, matrix, investigation, strategy = st.tabs([
        "Segmentation Overview",
        "ABC-XYZ Matrix",
        "Product Investigation",
        "Management Strategy"
    ])

    # ==========================================
    # TAB 1: OVERVIEW
    # ==========================================

    with overview:

        a, b = st.columns(2)

        with a:

            abc = (
                segmented[
                    ["product_id", "abc_class"]
                ]
                .drop_duplicates()
                ["abc_class"]
                .value_counts()
                .rename_axis("Class")
                .reset_index(name="Products")
            )

            fig = px.pie(
                abc,
                names="Class",
                values="Products",
                hole=0.55,
                title="ABC Product Classification",
                color="Class",
                color_discrete_map={
                    "A": "#16847B",
                    "B": "#3B82F6",
                    "C": "#64748B"
                }
            )

            render_chart(
                fig,
                use_container_width=True
            )

        with b:

            xyz = (
                segmented["xyz_class"]
                .value_counts()
                .rename_axis("Class")
                .reset_index(name="Records")
            )

            fig = px.pie(
                xyz,
                names="Class",
                values="Records",
                hole=0.55,
                title="XYZ Demand Variability",
                color="Class",
                color_discrete_map={
                    "X": "#16847B",
                    "Y": "#C58A35",
                    "Z": "#B94E59"
                }
            )

            render_chart(
                fig,
                use_container_width=True
            )

        fig = px.bar(
            summary,
            x="inventory_segment",
            y="inventory_value",
            color="inventory_segment",
            title="Inventory Investment by Segment",
            category_orders={
                "inventory_segment": SEGMENTS
            }
        )

        render_chart(
            fig,
            use_container_width=True
        )

        fig = px.bar(
            summary,
            x="inventory_segment",
            y="capital_at_risk",
            color="inventory_segment",
            title="Capital at Risk by Segment",
            category_orders={
                "inventory_segment": SEGMENTS
            }
        )

        render_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            summary.round(2),
            hide_index=True,
            use_container_width=True
        )

    # ==========================================
    # TAB 2: ABC-XYZ MATRIX
    # ==========================================

    with matrix:

        st.subheader("ABC-XYZ Intelligence Matrix")

        measure = st.selectbox(
            "Matrix Measurement",
            [
                "Inventory Records",
                "Inventory Cost",
                "Capital at Risk",
                "Stock Units"
            ]
        )

        measure_map = {
            "Inventory Records": "records",
            "Inventory Cost": "inventory_value",
            "Capital at Risk": "capital_at_risk",
            "Stock Units": "stock_units"
        }

        values = summary.set_index(
            "inventory_segment"
        )[measure_map[measure]]

        matrix_values = np.array([
            [
                values.get(a + x, 0)
                for x in ["X", "Y", "Z"]
            ]
            for a in ["A", "B", "C"]
        ])

        fig = px.imshow(
            matrix_values,
            x=[
                "X - Stable",
                "Y - Variable",
                "Z - Irregular"
            ],
            y=[
                "A - High Value",
                "B - Medium Value",
                "C - Low Value"
            ],
            text_auto=".2s",
            color_continuous_scale="Blues",
            aspect="auto",
            title=measure + " by Inventory Segment"
        )

        fig.update_layout(height=420)

        render_chart(
            fig,
            use_container_width=True
        )

        selected = st.selectbox(
            "Investigate Segment",
            SEGMENTS
        )

        subset = segmented[
            segmented["inventory_segment"]
            == selected
        ]

        a, b, c = st.columns(3)

        a.metric(
            "Records",
            f"{len(subset):,}"
        )

        b.metric(
            "Inventory Cost",
            f"{subset['capital_tied_up'].sum():,.2f}"
        )

        c.metric(
            "Capital at Risk",
            f"{subset['capital_at_risk'].sum():,.2f}"
        )

        st.info(STRATEGIES[selected])

    # ==========================================
    # TAB 3: PRODUCT INVESTIGATION
    # ==========================================

    with investigation:

        st.subheader("Segment Product Explorer")

        selected_segments = st.multiselect(
            "Inventory Segments",
            SEGMENTS,
            default=SEGMENTS
        )

        search = st.text_input(
            "Search Product ID or Name"
        )

        subset = segmented[
            segmented["inventory_segment"]
            .isin(selected_segments)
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
            )

            if "product_name" in subset.columns:

                mask = mask | (
                    subset["product_name"]
                    .astype(str)
                    .str.contains(
                        search,
                        case=False,
                        regex=False
                    )
                )

            subset = subset[mask]

        subset = subset.sort_values(
            "capital_at_risk",
            ascending=False
        )

        columns = [
            "product_id",
            "product_name",
            "store_id",
            "inventory_segment",
            "stock_on_hand",
            "sales_90d",
            "demand_variability",
            "capital_tied_up",
            "capital_at_risk",
            "segment_strategy"
        ]

        columns = [
            col for col in columns
            if col in subset.columns
        ]

        st.write(
            f"Matching records: {len(subset):,}"
        )

        st.dataframe(
            subset[columns].round(2),
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "Download Selected Inventory Segments",
            subset.to_csv(index=False),
            file_name="selected_inventory_segments.csv",
            mime="text/csv"
        )

    # ==========================================
    # TAB 4: MANAGEMENT STRATEGIES
    # ==========================================

    with strategy:

        st.subheader(
            "Segment-Based Management Strategies"
        )

        for segment in SEGMENTS:

            subset = segmented[
                segmented["inventory_segment"]
                == segment
            ]

            with st.expander(
                f"{segment} Segment - "
                f"{len(subset):,} Records"
            ):

                st.write(STRATEGIES[segment])

                a, b = st.columns(2)

                a.metric(
                    "Inventory Cost",
                    f"{subset['capital_tied_up'].sum():,.2f}"
                )

                b.metric(
                    "Capital at Risk",
                    f"{subset['capital_at_risk'].sum():,.2f}"
                )

        st.warning(
            "Segment classifications support management "
            "review. They should not independently "
            "trigger purchasing or clearance decisions."
        )

    st.divider()

    st.download_button(
        "Download Complete Segmentation Report",
        segmented.to_csv(index=False),
        file_name="inventory_segmentation.csv",
        mime="text/csv"
    )

    st.caption(
        "ABC classes use approximate 80% and 95% "
        "cumulative sales-value boundaries. XYZ uses "
        "coefficient-of-variation thresholds of 0.5 "
        "and 1.0. Products with no recorded 90-day "
        "sales are assigned to class Z. "
        "Classification is recalculated for the "
        "currently filtered inventory."
    )
