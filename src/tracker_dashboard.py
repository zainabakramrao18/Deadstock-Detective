
from datetime import date, timedelta

import pandas as pd
import streamlit as st
from src.ui_theme import render_chart
import plotly.express as px

from src.action_tracker import (
    STATUSES,
    PRIORITIES,
    TRANSITIONS,
    initialize_database,
    create_action,
    get_actions,
    update_action,
    get_action_history,
    calculate_tracker_summary
)


STATUS_COLORS = {
    "Pending": "#EAB308",
    "Approved": "#3B82F6",
    "In Progress": "#14B8A6",
    "Completed": "#22C55E",
    "Rejected": "#EF4444"
}


def money(value):

    return f"{value:,.2f}"


def show_tracker_dashboard(
    df,
    dataset_id="demo"
):

    initialize_database()

    st.title("Inventory Action Tracker")

    st.caption(
        "Assign, approve, execute and monitor "
        "inventory recovery decisions."
    )

    actions = get_actions(dataset_id)

    summary = calculate_tracker_summary(
        actions
    )

    # ==========================================
    # PERFORMANCE METRICS
    # ==========================================

    a, b, c, d = st.columns(4)

    a.metric(
        "Total Actions",
        summary["total_actions"]
    )

    b.metric(
        "Pending Approval",
        summary["pending_actions"]
    )

    c.metric(
        "In Progress",
        summary["in_progress_actions"]
    )

    d.metric(
        "Completed",
        summary["completed_actions"]
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Overdue Actions",
        summary["overdue_actions"]
    )

    b.metric(
        "Completion Rate",
        f"{summary['completion_rate']:.1f}%"
    )

    c.metric(
        "Reported Revenue",
        money(summary["reported_revenue"])
    )

    d.metric(
        "Reported Capital Released",
        money(
            summary["reported_capital_release"]
        )
    )

    st.caption(
        "Financial outcomes are manually reported "
        "for completed actions. They are not "
        "independently verified."
    )

    if summary["overdue_actions"] > 0:

        st.warning(
            f"{summary['overdue_actions']} actions "
            "have exceeded their deadlines."
        )

    st.divider()

    overview, create, manage, reports = st.tabs([
        "Action Overview",
        "Create Action",
        "Manage Actions",
        "Performance Reports"
    ])

    # ==========================================
    # TAB 1: ACTION OVERVIEW
    # ==========================================

    with overview:

        if actions.empty:

            st.info(
                "No actions have been created. "
                "Open the Create Action tab "
                "to assign your first task."
            )

        else:

            left, right = st.columns(2)

            with left:

                distribution = (
                    actions["status"]
                    .value_counts()
                    .rename_axis("Status")
                    .reset_index(name="Actions")
                )

                fig = px.pie(
                    distribution,
                    names="Status",
                    values="Actions",
                    hole=0.65,
                    color="Status",
                    color_discrete_map=STATUS_COLORS,
                    title="Action Status Distribution"
                )

                render_chart(
                    fig,
                    use_container_width=True
                )

            with right:

                priorities = (
                    actions["priority"]
                    .value_counts()
                    .rename_axis("Priority")
                    .reset_index(name="Actions")
                )

                fig = px.bar(
                    priorities,
                    x="Priority",
                    y="Actions",
                    title="Action Priority Distribution",
                    color_discrete_sequence=[
                        "#14B8A6"
                    ]
                )

                render_chart(
                    fig,
                    use_container_width=True
                )

            st.subheader("Action Register")

            status_filter = st.multiselect(
                "Filter Status",
                STATUSES,
                default=STATUSES,
                key="tracker_status_filter"
            )

            view = actions[
                actions["status"].isin(
                    status_filter
                )
            ].copy()

            overdue_only = st.checkbox(
                "Show overdue actions only"
            )

            if overdue_only:

                view = view[
                    view["is_overdue"]
                ]

            st.dataframe(
                view[[
                    "action_id",
                    "product_id",
                    "product_name",
                    "store_id",
                    "recommended_action",
                    "assigned_to",
                    "priority",
                    "status",
                    "deadline",
                    "is_overdue"
                ]],
                hide_index=True,
                use_container_width=True
            )

    # ==========================================
    # TAB 2: CREATE ACTION
    # ==========================================

    with create:

        st.subheader(
            "Create Action from Inventory Intelligence"
        )

        candidates = df[
            df["risk_category"].isin([
                "At Risk",
                "Potential Dead Stock",
                "Slow Moving",
                "Needs Review"
            ])
        ].copy()

        candidates = candidates.sort_values(
            "priority_index",
            ascending=False
        )

        search = st.text_input(
            "Search Product ID or Product Name",
            key="tracker_product_search"
        )

        if search:

            candidates = candidates[
                candidates["product_id"]
                .astype(str)
                .str.contains(
                    search,
                    case=False,
                    regex=False,
                    na=False
                )

                |

                candidates["product_name"]
                .astype(str)
                .str.contains(
                    search,
                    case=False,
                    regex=False,
                    na=False
                )
            ]

        candidates = candidates.reset_index(
            drop=True
        )

        if candidates.empty:

            st.warning(
                "No eligible inventory records found."
            )

        else:

            index = st.selectbox(
                "Select Product-Store Record",
                candidates.index,
                format_func=lambda i: (
                    f"{candidates.loc[i, 'product_id']} | "
                    f"{candidates.loc[i, 'store_id']}"
                ),
                key="tracker_product_selection"
            )

            product = candidates.loc[index]

            st.subheader(
                str(product["product_name"])
            )

            a, b, c = st.columns(3)

            a.metric(
                "Risk Score",
                f"{product['risk_score']:.1f}/100"
            )

            b.metric(
                "Stock on Hand",
                f"{product['stock_on_hand']:,.0f}"
            )

            c.metric(
                "Inventory Value",
                money(product["capital_tied_up"])
            )

            st.write(
                "**Recommended Action:**",
                product["recommended_action"]
            )

            st.write(
                product["recommendation_reason"]
            )

            if (
                product["recommended_action"]
                == "Evaluate Store Transfer"
            ):

                st.write(
                    "**Destination Store:**",
                    product["target_store"]
                )

                st.write(
                    "**Suggested Transfer Units:**",
                    product["suggested_transfer_units"]
                )

            with st.form("create_action_form"):

                assigned_to = st.text_input(
                    "Assign To",
                    placeholder="Enter manager or employee name"
                )

                priority = st.selectbox(
                    "Priority",
                    PRIORITIES,
                    index=2
                )

                deadline = st.date_input(
                    "Completion Deadline",
                    value=date.today()
                    + timedelta(days=7),
                    min_value=date.today()
                )

                notes = st.text_area(
                    "Implementation Notes",
                    placeholder=(
                        "Enter instructions for "
                        "the responsible employee..."
                    )
                )

                submitted = st.form_submit_button(
                    "Create Action",
                    type="primary",
                    use_container_width=True
                )

            if submitted:

                try:

                    action_id = create_action(
                        product=product,
                        dataset_id=dataset_id,
                        assigned_to=assigned_to,
                        priority=priority,
                        deadline=deadline,
                        notes=notes
                    )

                    st.session_state[
                        "tracker_message"
                    ] = (
                        f"Action #{action_id} "
                        "created successfully."
                    )

                    st.rerun()

                except Exception as error:

                    st.error(str(error))

    # ==========================================
    # TAB 3: MANAGE ACTIONS
    # ==========================================

    with manage:

        st.subheader(
            "Update Action Progress"
        )

        if actions.empty:

            st.info(
                "Create an action before "
                "managing its progress."
            )

        else:

            action_ids = actions[
                "action_id"
            ].tolist()

            lookup = actions.set_index(
                "action_id"
            )

            selected_id = st.selectbox(
                "Select Action",
                action_ids,
                format_func=lambda i: (
                    f"#{i} | "
                    f"{lookup.loc[i, 'product_id']} | "
                    f"{lookup.loc[i, 'status']}"
                )
            )

            selected = lookup.loc[selected_id]

            st.write(
                "**Product:**",
                selected["product_name"]
            )

            st.write(
                "**Store:**",
                selected["store_id"]
            )

            st.write(
                "**Action:**",
                selected["recommended_action"]
            )

            st.write(
                "**Current Status:**",
                selected["status"]
            )

            st.write(
                "**Original Inventory Value:**",
                money(selected["inventory_value"])
            )

            allowed_statuses = TRANSITIONS[
                selected["status"]
            ]

            new_status = st.selectbox(
                "Update Status",
                allowed_statuses,
                index=allowed_statuses.index(
                    selected["status"]
                ),
                key=(
                    f"tracker_status_{selected_id}_"
                    f"{selected['status']}"
                )
            )

            with st.form(
                f"update_action_{selected_id}"
            ):

                assigned_to = st.text_input(
                    "Assigned To",
                    value=selected["assigned_to"]
                )

                priority = st.selectbox(
                    "Priority",
                    PRIORITIES,
                    index=PRIORITIES.index(
                        selected["priority"]
                    )
                )

                deadline = st.date_input(
                    "Deadline",
                    value=date.fromisoformat(
                        selected["deadline"]
                    )
                )

                notes = st.text_area(
                    "Progress Notes",
                    value=selected["notes"] or ""
                )

                actual_units = 0
                actual_revenue = 0.0
                actual_capital = 0.0

                if new_status == "Completed":

                    st.subheader(
                        "Record Actual Business Outcomes"
                    )

                    st.caption(
                        "Record observed results only. "
                        "For transfers, moving stock "
                        "alone does not release capital."
                    )

                    actual_units = st.number_input(
                        "Actual Units Sold",
                        min_value=0,
                        value=int(
                            selected["actual_units_sold"]
                        ),
                        step=1
                    )

                    actual_revenue = st.number_input(
                        "Actual Sales Revenue",
                        min_value=0.0,
                        value=float(
                            selected["actual_revenue"]
                        ),
                        step=10.0
                    )

                    actual_capital = st.number_input(
                        "Actual Inventory Cost Released",
                        min_value=0.0,
                        max_value=float(
                            selected["inventory_value"]
                        ),
                        value=float(
                            selected[
                                "actual_capital_released"
                            ]
                        ),
                        step=1.0
                    )

                updated = st.form_submit_button(
                    "Save Action Update",
                    type="primary",
                    use_container_width=True
                )

            if updated:

                try:

                    update_action(
                        action_id=selected_id,
                        dataset_id=dataset_id,
                        status=new_status,
                        assigned_to=assigned_to,
                        priority=priority,
                        deadline=deadline,
                        notes=notes,
                        actual_units_sold=actual_units,
                        actual_revenue=actual_revenue,
                        actual_capital_released=actual_capital
                    )

                    st.session_state[
                        "tracker_message"
                    ] = "Action updated successfully."

                    st.rerun()

                except Exception as error:

                    st.error(str(error))

            st.divider()

            st.subheader("Action History")

            history = get_action_history(
                selected_id,
                dataset_id
            )

            st.dataframe(
                history,
                hide_index=True,
                use_container_width=True
            )

    # ==========================================
    # TAB 4: PERFORMANCE REPORTS
    # ==========================================

    with reports:

        st.subheader(
            "Operational Performance"
        )

        if actions.empty:

            st.info(
                "Performance reports will appear "
                "after actions have been created."
            )

        else:

            employee_summary = (
                actions.assign(
                    completed=(
                        actions["status"]
                        == "Completed"
                    ).astype(int)
                )
                .groupby(
                    "assigned_to",
                    as_index=False
                )
                .agg(
                    assigned_actions=(
                        "action_id", "size"
                    ),
                    completed_actions=(
                        "completed", "sum"
                    ),
                    reported_revenue=(
                        "actual_revenue", "sum"
                    ),
                    reported_capital_release=(
                        "actual_capital_released",
                        "sum"
                    )
                )
            )

            employee_summary[
                "completion_rate"
            ] = (

                employee_summary[
                    "completed_actions"
                ]

                /

                employee_summary[
                    "assigned_actions"
                ]

                * 100

            ).round(2)

            fig = px.bar(
                employee_summary,
                x="assigned_to",
                y=[
                    "assigned_actions",
                    "completed_actions"
                ],
                barmode="group",
                title="Action Completion by Assignee"
            )

            render_chart(
                fig,
                use_container_width=True
            )

            st.dataframe(
                employee_summary,
                hide_index=True,
                use_container_width=True
            )

            completed = actions[
                actions["status"] == "Completed"
            ].copy()

            if not completed.empty:

                store_performance = (
                    completed.groupby(
                        "store_id",
                        as_index=False
                    )
                    .agg(
                        reported_revenue=(
                            "actual_revenue", "sum"
                        ),
                        reported_capital_release=(
                            "actual_capital_released",
                            "sum"
                        )
                    )
                )

                fig = px.bar(
                    store_performance,
                    x="store_id",
                    y="reported_capital_release",
                    title="Reported Capital Release by Store",
                    color_discrete_sequence=[
                        "#14B8A6"
                    ]
                )

                render_chart(
                    fig,
                    use_container_width=True
                )

            st.download_button(
                "Download Action Tracking Report",
                actions.to_csv(index=False),
                file_name="action_tracking_report.csv",
                mime="text/csv"
            )

            st.download_button(
                "Download Employee Performance Report",
                employee_summary.to_csv(index=False),
                file_name="employee_performance.csv",
                mime="text/csv"
            )

    message = st.session_state.pop(
        "tracker_message",
        None
    )

    if message:

        st.success(message)

    st.caption(
        "Actions are stored in a local SQLite database. "
        "Existing tasks are not restricted by the "
        "inventory sidebar filters."
    )
