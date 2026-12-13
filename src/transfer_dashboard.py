
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from src.recommendations import calculate_transfer_summary


def show_transfer_dashboard(df):

    st.title("Smart Transfer Optimizer")

    st.caption(
        "Capacity-aware inventory redistribution "
        "across your retail network."
    )

    required_columns = [
        "target_capacity_before",
        "target_capacity_after",
        "transfer_inventory_value",
        "source_stock_after_transfer",
        "source_reserved_units",
        "target_sales_30d",
        "target_stock_on_hand"
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:

        st.error(
            "Optimized transfer data is missing. "
            "Run the updated recommendation engine "
            "and refresh predictions."
        )

        return

    transfers = df[
        df["recommended_action"]
        == "Evaluate Store Transfer"
    ].copy()

    if transfers.empty:

        st.info(
            "No eligible transfer opportunities "
            "match the current filters."
        )

        return

    # ==============================================
    # TRANSFER FILTERS
    # ==============================================

    st.subheader("Transfer Filters")

    left, right = st.columns(2)

    with left:

        sources = sorted(
            transfers["store_id"].unique()
        )

        selected_sources = st.multiselect(
            "Source Stores",
            sources,
            default=sources,
            key="transfer_sources"
        )

    with right:

        destinations = sorted(
            transfers["target_store"].unique()
        )

        selected_destinations = st.multiselect(
            "Destination Stores",
            destinations,
            default=destinations,
            key="transfer_destinations"
        )

    transfers = transfers[
        transfers["store_id"].isin(selected_sources)
        & transfers["target_store"].isin(
            selected_destinations
        )
    ].copy()

    if transfers.empty:

        st.warning(
            "No transfers match your selected filters."
        )

        return

    summary = calculate_transfer_summary(transfers)

    # ==============================================
    # EXECUTIVE METRICS
    # ==============================================

    a, b, c = st.columns(3)

    a.metric(
        "Optimized Transfer Plans",
        summary["transfer_opportunities"]
    )

    b.metric(
        "Units to Redistribute",
        f"{summary['total_transfer_units']:,}"
    )

    c.metric(
        "Redistributable Inventory Value",
        f"{summary['transfer_inventory_value']:,.2f}"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Source Stores",
        summary["source_stores"]
    )

    b.metric(
        "Destination Stores",
        summary["destination_stores"]
    )

    c.metric(
        "Unique Transfer Products",
        summary["unique_transfer_products"]
    )

    st.divider()

    # ==============================================
    # SANKEY REDISTRIBUTION NETWORK
    # ==============================================

    st.subheader("Inventory Redistribution Network")

    routes = (
        transfers.groupby(
            ["store_id", "target_store"],
            as_index=False
        )["suggested_transfer_units"]
        .sum()
        .sort_values(
            "suggested_transfer_units",
            ascending=False
        )
    )

    max_routes = st.slider(
        "Number of routes to visualize",
        min_value=1,
        max_value=max(2, len(routes)),
        value=min(15, len(routes)),
        key="transfer_route_limit"
    )

    routes = routes.head(max_routes)

    source_labels = [
        f"From {store}"
        for store in routes["store_id"].unique()
    ]

    target_labels = [
        f"To {store}"
        for store in routes["target_store"].unique()
    ]

    labels = source_labels + target_labels

    node_map = {
        label: index
        for index, label in enumerate(labels)
    }

    source_indices = [
        node_map[f"From {store}"]
        for store in routes["store_id"]
    ]

    target_indices = [
        node_map[f"To {store}"]
        for store in routes["target_store"]
    ]

    fig = go.Figure(
        go.Sankey(
            arrangement="snap",

            node=dict(
                pad=20,
                thickness=18,
                label=labels,
                color=(
                    ["#64748B"] * len(source_labels)
                    + ["#14B8A6"] * len(target_labels)
                ),
                line=dict(
                    color="#334155",
                    width=0.5
                )
            ),

            link=dict(
                source=source_indices,
                target=target_indices,
                value=routes[
                    "suggested_transfer_units"
                ].tolist(),
                color="rgba(20,184,166,0.35)"
            )
        )
    )

    fig.update_layout(
        height=550,
        font_size=12,
        margin=dict(
            l=20, r=20, t=20, b=20
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "Flow thickness represents proposed "
        "transfer quantities. Hover over a flow "
        "to inspect its unit count."
    )

    # ==============================================
    # STORE-LEVEL ANALYTICS
    # ==============================================

    left, right = st.columns(2)

    with left:

        outgoing = (
            transfers.groupby(
                "store_id",
                as_index=False
            )["suggested_transfer_units"]
            .sum()
            .nlargest(
                10,
                "suggested_transfer_units"
            )
        )

        fig = px.bar(
            outgoing,
            x="suggested_transfer_units",
            y="store_id",
            orientation="h",
            title="Top Source Stores",
            color_discrete_sequence=["#F97316"],
            labels={
                "suggested_transfer_units":
                    "Outgoing Units",
                "store_id": "Store"
            }
        )

        fig.update_yaxes(
            categoryorder="total ascending"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with right:

        incoming = (
            transfers.groupby(
                "target_store",
                as_index=False
            )["suggested_transfer_units"]
            .sum()
            .nlargest(
                10,
                "suggested_transfer_units"
            )
        )

        fig = px.bar(
            incoming,
            x="suggested_transfer_units",
            y="target_store",
            orientation="h",
            title="Top Destination Stores",
            color_discrete_sequence=["#14B8A6"],
            labels={
                "suggested_transfer_units":
                    "Incoming Units",
                "target_store": "Store"
            }
        )

        fig.update_yaxes(
            categoryorder="total ascending"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.divider()

    # ==============================================
    # TRANSFER INVESTIGATION
    # ==============================================

    st.subheader("Individual Transfer Investigation")

    transfers = transfers.sort_values(
        "priority_index",
        ascending=False
    ).reset_index(drop=True)

    index = st.selectbox(
        "Select Transfer Plan",
        transfers.index,
        format_func=lambda i: (
            f"{transfers.loc[i, 'product_id']} | "
            f"{transfers.loc[i, 'store_id']} "
            f"to {transfers.loc[i, 'target_store']}"
        ),
        key="transfer_investigation"
    )

    product = transfers.loc[index]

    st.write(
        "**Product:**",
        product["product_name"]
    )

    source_before = float(
        product["stock_on_hand"]
    )

    units = int(
        product["suggested_transfer_units"]
    )

    source_after = float(
        product["source_stock_after_transfer"]
    )

    target_original = float(
        product["target_stock_on_hand"]
    )

    target_after = target_original + units

    a, b, c = st.columns(3)

    a.metric(
        "Source Store",
        str(product["store_id"])
    )

    b.metric(
        "Transfer Quantity",
        f"{units} units"
    )

    c.metric(
        "Destination Store",
        str(product["target_store"])
    )

    comparison = pd.DataFrame({
        "Location": [
            "Source Store",
            "Source Store",
            "Destination Store",
            "Destination Store"
        ],
        "Stage": [
            "Before",
            "After",
            "Before",
            "After"
        ],
        "Stock Units": [
            source_before,
            source_after,
            target_original,
            target_after
        ]
    })

    fig = px.bar(
        comparison,
        x="Location",
        y="Stock Units",
        color="Stage",
        barmode="group",
        text_auto=True,
        title="Individual Transfer Impact",
        color_discrete_map={
            "Before": "#64748B",
            "After": "#14B8A6"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "Destination comparison illustrates this "
        "individual transfer only, not the combined "
        "impact of all incoming allocations."
    )

    a, b, c = st.columns(3)

    a.metric(
        "Source 30-Day Sales",
        f"{product['sales_30d']:,.0f}"
    )

    b.metric(
        "Destination 30-Day Sales",
        f"{product['target_sales_30d']:,.0f}"
    )

    c.metric(
        "Inventory Value Moved",
        f"{product['transfer_inventory_value']:,.2f}"
    )

    # ==============================================
    # CAPACITY UTILIZATION
    # ==============================================

    st.subheader("Allocation Capacity")

    before = float(
        product["target_capacity_before"]
    )

    after = float(
        product["target_capacity_after"]
    )

    utilization = (
        units / before
        if before > 0 else 0
    )

    st.progress(
        min(1.0, max(0.0, utilization))
    )

    st.write(
        f"**Available capacity before allocation:** "
        f"{before:,.0f} units"
    )

    st.write(
        f"**Remaining capacity after allocation:** "
        f"{after:,.0f} units"
    )

    st.write(
        f"**Source reserve requirement:** "
        f"{product['source_reserved_units']:,.0f} units"
    )

    if (
        units <= before
        and source_after >= product[
            "source_reserved_units"
        ]
        and after >= 0
    ):

        st.success(
            "Allocation satisfies estimated "
            "source reserve and destination "
            "demand-capacity constraints."
        )

    else:

        st.error(
            "Allocation requires further review."
        )

    st.info(
        product["recommendation_reason"]
    )

    st.divider()

    # ==============================================
    # EXECUTION PLAN
    # ==============================================

    st.subheader("Optimized Transfer Execution Plan")

    columns = [
        "product_id",
        "product_name",
        "store_id",
        "target_store",
        "suggested_transfer_units",
        "source_reserved_units",
        "source_stock_after_transfer",
        "target_capacity_before",
        "target_capacity_after",
        "transfer_inventory_value"
    ]

    plan = transfers[columns].copy()

    plan = plan.rename(columns={
        "product_id": "Product ID",
        "product_name": "Product",
        "store_id": "Source Store",
        "target_store": "Destination Store",
        "suggested_transfer_units": "Transfer Units",
        "source_reserved_units": "Source Reserve",
        "source_stock_after_transfer":
            "Source Remaining Stock",
        "target_capacity_before":
            "Capacity Before",
        "target_capacity_after":
            "Capacity After",
        "transfer_inventory_value":
            "Inventory Value"
    })

    st.dataframe(
        plan,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download Optimized Transfer Plan",
        plan.to_csv(index=False).encode("utf-8"),
        file_name="optimized_transfer_plan.csv",
        mime="text/csv",
        type="primary",
        key="optimized_transfer_download"
    )

    st.warning(
        "Transfer plans use estimated demand based "
        "on recent sales. Physical storage capacity, "
        "transportation costs, delivery times and "
        "operational constraints require verification. "
        "Redistributed inventory value is not "
        "realized financial recovery."
    )
