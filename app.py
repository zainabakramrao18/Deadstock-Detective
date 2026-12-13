
from pathlib import Path
import json
import uuid

import streamlit as st
import pandas as pd
import plotly.express as px

from src.recovery import simulate_recovery
from src.financial_analysis import calculate_financial_summary
from src.pipeline import read_uploaded_file, run_pipeline
from src.transfer_dashboard import show_transfer_dashboard
from src.ai_dashboard import show_ai_dashboard
from src.forecast_dashboard import show_forecast_dashboard
from src.segmentation_dashboard import show_segmentation_dashboard
from src.warning_dashboard import show_warning_dashboard
from src.copilot_dashboard import show_copilot_dashboard
from src.markdown_dashboard import show_markdown_dashboard
from src.tracker_dashboard import show_tracker_dashboard
from src.report_dashboard import show_report_dashboard
from src.upload_dashboard import show_universal_upload
from src.ui_theme import apply_premium_theme, show_command_center_banner, render_chart, ACCENTS
from src.scenario_dashboard import show_scenario_dashboard
from src.auth import require_login, auth_configured, scoped_dataset_id


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "models"

st.set_page_config(
    page_title="DeadStock Detective",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="auto"
)

apply_premium_theme()
require_login()

COLORS = {
    "Healthy": "#12A594",
    "Slow Moving": "#E09B2D",
    "At Risk": "#E8743B",
    "Potential Dead Stock": "#D9486E",
    "Needs Review": "#94A3B8"
}


PAGE_GROUPS = {
    "Overview": ["Executive Overview", "Risk Detective", "Early Warning Center"],
    "Predict": ["AI Predictions", "Demand Forecast", "Inventory Segmentation"],
    "Recover": ["Transfer Optimizer", "Action Center", "Recovery Lab", "What-If Studio", "Markdown Optimizer"],
    "Manage": ["Action Tracker", "Report Center", "Universal Upload", "Data & Reports"],
}
PAGES = [page for pages in PAGE_GROUPS.values() for page in pages]


# ==================================================
# DATA LOADING
# ==================================================

@st.cache_data
def load_inventory(file_version):

    return pd.read_csv(
        DATA_DIR / "final_inventory.csv",
        low_memory=False
    )


@st.cache_data
def load_metrics(file_version):

    with open(
        MODEL_DIR / "model_metrics.json",
        encoding="utf-8"
    ) as file:

        return json.load(file)


# ==================================================
# HELPERS
# ==================================================

def money(value):

    return f"{value:,.2f}"


def download_report(data, filename, key):

    st.download_button(
        "Download CSV report",
        data.to_csv(index=False).encode("utf-8"),
        file_name=filename,
        mime="text/csv",
        key=key
    )


def show_table(data):

    st.dataframe(
        data.rename(columns=lambda name: str(name).replace("_", " ").title()),
        hide_index=True,
        use_container_width=True
    )


def show_chart(fig):

    fig.update_layout(
        template="deadstock",
        margin=dict(l=24, r=24, t=60, b=32)
    )

    render_chart(
        fig,
        use_container_width=True,
        theme=None
    )


def show_executive_brief(data, summary):
    with st.container(key="executive_brief"):
        st.subheader("✦ AI Executive Briefing")
        st.caption("Automated, data-grounded intelligence • current filtered snapshot • rule-based summary")
        exposure = float(summary["risk_percentage"])
        st.write(f"**Financial exposure:** {exposure:.1f}% of inventory cost is flagged at risk. This is exposure, not a realized loss.")
        stores = data.groupby("store_id")["capital_at_risk"].sum().sort_values(ascending=False)
        if not stores.empty and stores.iloc[0] > 0:
            st.write(f"**Priority location:** {stores.index[0]} has the highest flagged inventory cost ({money(stores.iloc[0])}). Review its highest-priority records first.")
        transfers = data[data["suggested_transfer_units"] > 0]
        st.write(f"**Redistribution:** {len(transfers):,} proposed product-store transfers covering {transfers['suggested_transfer_units'].sum():,.0f} units. Confirm demand and transport costs before approval.")
        if "ml_inactivity_probability" in data:
            count = int((data["ml_inactivity_probability"] >= 79).sum())
            st.write(f"**Predictive watchlist:** {count:,} records exceed the model's 79% score threshold. Scores are not calibrated probabilities.")
        st.markdown("**Recommended next steps**")
        a,b,c = st.columns(3)
        for col, label, target in [(a,"Investigate risk","Risk Detective"),(b,"Review transfers","Transfer Optimizer"),(c,"Simulate recovery","What-If Studio")]:
            col.button(label, key="brief_"+target, use_container_width=True, on_click=lambda p=target: st.session_state.update(navigation=p))
        st.caption("Monetary values use source-dataset units. Recommendations require human review.")


def reset_filters():

    st.session_state["dataset_version"] += 1

    for key in [

        "markdown_results",

        "markdown_settings",

        "generated_pdf",

        "generated_excel",

        "universal_prepared"

    ]:

        st.session_state.pop(key, None)


def search_inventory(data, search):

    if not search:
        return data

    return data[

        data["product_name"].astype(str).str.contains(
            search,
            case=False,
            regex=False,
            na=False
        )

        |

        data["product_id"].astype(str).str.contains(
            search,
            case=False,
            regex=False,
            na=False
        )

    ].copy()


# ==================================================
# SESSION STATE
# ==================================================

if "dataset_version" not in st.session_state:

    st.session_state["dataset_version"] = 0


try:

    custom_mode = (
        "custom_inventory" in st.session_state
    )

    if custom_mode:

        df = st.session_state["custom_inventory"]

        if "custom_dataset_id" not in st.session_state:

            st.session_state["custom_dataset_id"] = (
                "custom-" + uuid.uuid4().hex
            )

        dataset_id = st.session_state[
            "custom_dataset_id"
        ]

    else:

        inventory_path = (
            DATA_DIR / "final_inventory.csv"
        )

        df = load_inventory(
            inventory_path.stat().st_mtime_ns
        )

        dataset_id = "demo"

    metrics_path = (
        MODEL_DIR / "model_metrics.json"
    )

    metrics = load_metrics(
        metrics_path.stat().st_mtime_ns
    )

except FileNotFoundError:

    st.error(
        "Required backend files are missing. "
        "Run the backend modules first."
    )

    st.stop()


if df.empty:

    st.error(
        "The active inventory dataset is empty."
    )

    st.stop()


if st.session_state.pop(
    "universal_analysis_complete",
    False
):

    st.session_state[
        "navigation"
    ] = "Executive Overview"

    st.success(
        "Your custom dataset has been analyzed "
        "successfully. All applicable dashboards "
        "now use your uploaded data."
    )


dataset_id = scoped_dataset_id(dataset_id)


# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.title("◈ DeadStock Detective")
st.sidebar.caption("INTELLIGENCE WORKSPACE · 5.0")

if custom_mode:

    st.sidebar.success(
        "Custom Dataset Active"
    )

    for filename in st.session_state.get(
        "uploaded_filenames", []
    ):

        st.sidebar.caption(filename)

else:

    st.sidebar.info(
        "Demo Dataset Active"
    )

current_navigation = st.session_state.get("navigation")

if current_navigation not in PAGES:
    current_navigation = st.session_state["navigation"] = PAGES[0]


def open_section():
    section = st.session_state["nav_group"]
    if section:
        st.session_state["navigation"] = PAGE_GROUPS[section][0]


st.session_state["nav_group"] = next(
    name for name, pages in PAGE_GROUPS.items() if current_navigation in pages
)

with st.container(key="enterprise_header"):
    brand, search, appearance, account = st.columns([2, 3, 1.4, 1.7], vertical_alignment="center")
    with brand:
        st.markdown("**◈ DeadStock Detective**")
        st.caption("Inventory intelligence")
    with search:
        query = st.text_input("Global search", placeholder="Search products, stores, risks or pages", key="global_search", label_visibility="collapsed").strip()
    with appearance:
        with st.popover("Appearance", use_container_width=True):
            st.toggle("Dark mode", key="dark_mode")
            st.selectbox("Accent color", list(ACCENTS), key="accent_palette")
            st.selectbox("Bar thickness", ["Slim", "Balanced", "Wide"], index=1, key="bar_density")
            st.toggle("Dashboard animations", value=True, key="motion_enabled")
    with account:
        if auth_configured() and st.user.is_logged_in:
            with st.popover("Account", use_container_width=True):
                st.write(st.user.get("email", "Google user"))
                st.button("Log out", on_click=st.logout)
        elif auth_configured():
            st.button("Connect Google", on_click=st.login, use_container_width=True)
        else:
            with st.popover("Connect account", use_container_width=True):
                st.info("Google sign-in requires the administrator to configure Streamlit authentication secrets.")
    if not query:
        with st.expander("Search suggestions"):
            st.caption("Search across the active dataset, including records outside your sidebar filters.")
            examples = ["Potential Dead Stock", "At Risk", "Demand Forecast", "Transfer"]
            for column in ("product_id", "store_id"):
                values = df[column].dropna()
                if not values.empty:
                    examples.append(str(values.iloc[0]))
            cols = st.columns(3)
            for i, example in enumerate(dict.fromkeys(examples)):
                cols[i % 3].button(example, key=f"global_suggestion_{i}", use_container_width=True,
                    on_click=lambda q=example: st.session_state.update(global_search=q))
    if query:
        matching_pages = [p for p in PAGES if query.casefold() in p.casefold()]
        for match in matching_pages:
            st.button(match, key="search_page_"+match, on_click=lambda p=match: st.session_state.update(navigation=p))
        mask = pd.Series(False, index=df.index)
        for column in ("product_id", "product_name", "store_id", "risk_category", "division", "category"):
            mask |= df[column].astype(str).str.contains(query, case=False, regex=False, na=False)
        matches = df.loc[mask, ["product_id", "product_name", "store_id", "risk_category"]]
        st.caption(f"{len(matches):,} matching inventory records in the active dataset")
        if not matches.empty:
            st.caption("Showing up to 10 matching records. Search does not change dashboard filters.")
            show_table(matches.head(10))
        elif not matching_pages:
            st.info("No matches. Try a product name, store ID, risk category or dashboard name.")

current_navigation = st.session_state.get("navigation", PAGES[0])
st.session_state["nav_group"] = next(name for name, pages in PAGE_GROUPS.items() if current_navigation in pages)

with st.sidebar.container(key="side_navigation"):
    icons = dict(zip(PAGES, ["▦","⌕","⚑","✦","↗","▥","⇄","✓","◈","◇","%","☷","▤","↑","▧"]))
    for group, pages in PAGE_GROUPS.items():
        st.caption(group.upper())
        for destination in pages:
            st.button(f"{icons[destination]}  {destination}", key="nav_"+destination,
                      type="primary" if current_navigation == destination else "secondary",
                      use_container_width=True,
                      on_click=lambda p=destination: st.session_state.update(navigation=p))
    page = current_navigation

@st.dialog("Inventory Copilot", width="large")
def open_copilot():
    show_copilot_dashboard(filtered)


# ==================================================
# GLOBAL FILTERS
# ==================================================

st.sidebar.divider()

st.sidebar.subheader("Filters")
st.sidebar.caption("Leave a filter empty to include everything. Transfers filter source stores; Action Tracker shows all your tasks.")

version = st.session_state["dataset_version"]

divisions = sorted(
    df["division"].dropna().unique()
)

selected_divisions = st.sidebar.multiselect(

    "Product division",

    divisions,

    placeholder="All divisions",

    key=f"division_filter_{version}"

)

stores = sorted(
    df["store_id"].dropna().unique()
)

selected_stores = st.sidebar.multiselect(

    "Retail stores",

    stores,

    placeholder="All stores",

    key=f"store_filter_{version}"

)

filtered = df[

    df["division"].isin(selected_divisions or divisions)

    &

    df["store_id"].isin(selected_stores or stores)

].copy()

st.sidebar.divider()

st.sidebar.caption(
    "Analysis date: "
    + str(df["analysis_date"].iloc[0])
)

st.sidebar.caption(
    "Monetary values use source-dataset units."
)

st.sidebar.caption(
    "Powered by Random Forest and "
    "inventory intelligence rules."
)


if custom_mode:

    if st.sidebar.button(

        "Restore Demo Dataset",

        use_container_width=True

    ):

        for key in [

            "custom_inventory",

            "custom_dataset_id",

            "uploaded_filenames"

        ]:

            st.session_state.pop(key, None)

        reset_filters()

        st.rerun()


with st.container(key="floating_copilot"):
    if st.button("💬", key="open_copilot", help="Open inventory assistant"):
        open_copilot()

if (

    filtered.empty

    and page not in [

        "Data & Reports",

        "Action Tracker",

        "Universal Upload"

    ]

):

    st.warning(
        "No inventory matches your filters. "
        "Select a division and store."
    )

    st.stop()


# ==================================================
# PAGE 1: EXECUTIVE OVERVIEW
# ==================================================

if page == "Executive Overview":

    show_command_center_banner()
    st.subheader("Executive Overview")

    st.caption(
        "Inventory visibility. Financial intelligence. "
        "Actionable recovery."
    )

    if custom_mode:

        st.info(
            "You are viewing your uploaded dataset."
        )

    summary = calculate_financial_summary(
        filtered
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Inventory Value",
        money(summary["total_inventory_value"])
    )

    b.metric(
        "Capital at Risk",
        money(summary["capital_at_risk"])
    )

    c.metric(
        "Risk Exposure",
        f"{summary['risk_percentage']:.1f}%"
    )

    d.metric(
        "Unique Products",
        f"{summary['total_products']:,}"
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Retail Stores",
        summary["total_stores"]
    )

    b.metric(
        "Inventory Units",
        f"{summary['total_units']:,.0f}"
    )

    c.metric(
        "Potential Dead Stock Units",
        f"{summary['dead_stock_units']:,.0f}"
    )

    d.metric(
        "Transfer Opportunities",
        int(
            (
                filtered["suggested_transfer_units"] > 0
            ).sum()
        )
    )

    import plotly.graph_objects as go
    health_score = max(0.0, min(100.0, 100.0 - float(summary["risk_percentage"])))
    health_col, brief_col = st.columns([1, 2])
    with health_col:
        gauge = go.Figure(go.Indicator(mode="gauge+number", value=health_score,
            number={"suffix": "%", "valueformat": ".1f"},
            title={"text": "Capital health"},
            gauge={"axis": {"range": [0, 100]}, "bar": {"color": "#16847B"},
                   "steps": [{"range": [0, 40], "color": "#F4DCE2"},
                             {"range": [40, 70], "color": "#F5E8CF"},
                             {"range": [70, 100], "color": "#D9EEE9"}]}))
        gauge.update_layout(height=290)
        show_chart(gauge)
        st.caption("100% minus flagged inventory cost share; not an ML probability.")
    with brief_col:
        show_executive_brief(filtered, summary)

    st.divider()

    left, right = st.columns(2)

    with left:

        health = (

            filtered["risk_category"]

            .value_counts()

            .rename_axis("Category")

            .reset_index(name="Records")

        )

        fig = px.pie(

            health,

            names="Category",

            values="Records",

            hole=0.65,

            color="Category",

            color_discrete_map=COLORS,

            title="Inventory Health Distribution"

        )

        show_chart(fig)

    with right:

        exposure = filtered.groupby(

            "division",

            as_index=False

        )["capital_at_risk"].sum()

        fig = px.bar(

            exposure,

            x="division",

            y="capital_at_risk",

            title="Financial Exposure by Division",

            color_discrete_sequence=["#6D5DE7"],

            labels={

                "division": "Product Division",

                "capital_at_risk": "Capital at Risk"

            }

        )

        show_chart(fig)

    store_risk = (

        filtered.groupby(

            "store_id",

            as_index=False

        )["capital_at_risk"]

        .sum()

        .nlargest(10, "capital_at_risk")

    )

    fig = px.bar(

        store_risk,

        x="capital_at_risk",

        y="store_id",

        orientation="h",

        title="Top 10 Stores by Financial Exposure",

        color_discrete_sequence=["#D9486E"],

        labels={

            "store_id": "Store",

            "capital_at_risk": "Capital at Risk"

        }

    )

    fig.update_yaxes(
        categoryorder="total ascending"
    )

    show_chart(fig)

    st.subheader("Priority Investigations")

    show_table(

        filtered.nlargest(

            10, "priority_index"

        )[[

            "product_id",

            "product_name",

            "store_id",

            "risk_category",

            "risk_score",

            "capital_tied_up",

            "recommended_action"

        ]]

    )

    st.info(
        "Capital at risk represents flagged inventory "
        "cost, not a realized financial loss."
    )


# ==================================================
# PAGE 2: RISK DETECTIVE
# ==================================================

elif page == "Risk Detective":

    st.title("Risk Detective")

    st.caption(
        "Identify inactive inventory and understand "
        "why individual products are at risk."
    )

    search = st.text_input(
        "Search product name or product ID"
    )

    st.caption("Select risk classifications to include in your investigation.")
    categories = st.pills("Risk Classification", list(COLORS.keys()), default=list(COLORS.keys()), selection_mode="multi", key="risk_classification_pills")

    minimum_risk = st.slider(
        "Minimum Risk Score",
        0, 100, 0
    )

    results = filtered[

        filtered["risk_category"].isin(categories)

        &

        (filtered["risk_score"] >= minimum_risk)

    ].copy()

    results = search_inventory(
        results, search
    )

    results = results.sort_values(

        "priority_index",

        ascending=False

    )

    a, b = st.columns(2)

    a.metric(
        "Matching Records",
        f"{len(results):,}"
    )

    b.metric(
        "Matching Inventory Value",
        money(results["capital_tied_up"].sum())
    )

    show_table(results[[

        "product_id",

        "product_name",

        "store_id",

        "stock_on_hand",

        "sales_30d",

        "risk_score",

        "risk_category",

        "capital_tied_up"

    ]])

    if not results.empty:

        st.subheader("Product Investigation")

        index = st.selectbox(

            "Select Product-Store Record",

            results.index,

            format_func=lambda i: (

                f"{results.loc[i, 'product_id']} | "

                f"{results.loc[i, 'store_id']}"

            ),

            key=f"investigation_{version}"

        )

        product = results.loc[index]

        st.subheader(
            str(product["product_name"])
        )

        a, b, c, d = st.columns(4)

        a.metric(
            "Risk Score",
            f"{product['risk_score']:.1f}/100"
        )

        b.metric(
            "Stock on Hand",
            f"{product['stock_on_hand']:,.0f}"
        )

        c.metric(
            "Capital Tied Up",
            money(product["capital_tied_up"])
        )

        d.metric(
            "ML Inactivity Score",
            f"{product['ml_inactivity_probability']:.1f}%"
        )

        st.progress(
            float(product["risk_score"]) / 100
        )

        st.write(
            "**Classification:**",
            product["risk_category"]
        )

        st.write(
            "**Risk Explanation:**",
            product["risk_reason"]
        )

        st.write(
            "**Recommended Action:**",
            product["recommended_action"]
        )

        st.write(
            product["recommendation_reason"]
        )

        st.subheader("Historical Sales")

        sales_history = pd.DataFrame({

            "Period": [

                "Days 61–90",

                "Days 31–60",

                "Most Recent 30 Days"

            ],

            "Units Sold": [

                product["sales_90d"]
                - product["sales_60d"],

                product["sales_60d"]
                - product["sales_30d"],

                product["sales_30d"]

            ]

        })

        fig = px.bar(

            sales_history,

            x="Period",

            y="Units Sold",

            color_discrete_sequence=["#6D5DE7"]

        )

        show_chart(fig)

    download_report(

        results,

        "risk_investigation.csv",

        "risk_download"

    )


# ==================================================
# PAGE 3: AI PREDICTIONS
# ==================================================

elif page == "AI Predictions":

    show_ai_dashboard(

        filtered,

        metrics,

        custom_mode

    )


# ==================================================
# PAGE 4: DEMAND FORECAST
# ==================================================

elif page == "Demand Forecast":

    show_forecast_dashboard(

        filtered,

        custom_mode

    )


# ==================================================
# PAGE 5: INVENTORY SEGMENTATION
# ==================================================

elif page == "Inventory Segmentation":

    show_segmentation_dashboard(filtered)


# ==================================================
# PAGE 6: EARLY WARNING CENTER
# ==================================================

elif page == "Early Warning Center":

    show_warning_dashboard(filtered)


# ==================================================
# PAGE 7: TRANSFER OPTIMIZER
# ==================================================

elif page == "Transfer Optimizer":

    st.caption(
        "Global store filters apply to source stores. "
        "Destination stores can be filtered on this page."
    )

    show_transfer_dashboard(filtered)


# ==================================================
# PAGE 8: ACTION CENTER
# ==================================================

elif page == "Action Center":

    st.title("Intelligent Action Center")

    st.caption(
        "Turn inventory intelligence into "
        "practical business decisions."
    )

    st.info("1. Review highest-priority records. 2. Validate the proposed discount or transfer. 3. Assign an approved action in Action Tracker.")
    urgent = filtered[filtered["risk_category"].isin(["At Risk", "Potential Dead Stock"])]
    a,b,c = st.columns(3)
    a.metric("Priority records", f"{len(urgent):,}")
    b.metric("Flagged inventory cost", money(urgent["capital_tied_up"].sum()))
    c.metric("Transfer candidates", int((filtered["suggested_transfer_units"] > 0).sum()))
    actions = (

        filtered["recommended_action"]

        .value_counts()

        .rename_axis("Action")

        .reset_index(name="Records")

    )

    fig = px.bar(

        actions,

        x="Records",

        y="Action",

        orientation="h",

        title="Recommended Business Actions",

        color_discrete_sequence=["#6D5DE7"]

    )

    fig.update_yaxes(
        categoryorder="total ascending"
    )

    show_chart(fig)

    selected_action = st.selectbox(

        "Filter Recommended Action",

        ["All Actions"]

        + sorted(

            filtered["recommended_action"]

            .dropna()

            .unique()

            .tolist()

        )

    )

    recommendations = filtered.copy()

    if selected_action != "All Actions":

        recommendations = recommendations[

            recommendations["recommended_action"]

            == selected_action

        ]

    recommendations = recommendations.sort_values(

        "priority_index",

        ascending=False

    )

    show_table(recommendations[[

        "product_id",

        "product_name",

        "store_id",

        "risk_category",

        "capital_tied_up",

        "recommended_action",

        "suggested_discount_percent",

        "recommendation_reason"

    ]])

    download_report(

        recommendations,

        "recommended_actions.csv",

        "action_download"

    )

    st.info(
        "Use Action Tracker to assign recommendations "
        "and monitor implementation."
    )

    st.divider()

    st.subheader(
        "Cross-Store Transfer Intelligence"
    )

    transfers = filtered[

        filtered["suggested_transfer_units"] > 0

    ].copy()

    a, b = st.columns(2)

    a.metric(
        "Transfer Opportunities",
        len(transfers)
    )

    b.metric(
        "Candidate Transfer Units",
        f"{transfers['suggested_transfer_units'].sum():,.0f}"
    )

    show_table(transfers[[

        "product_id",

        "product_name",

        "store_id",

        "target_store",

        "suggested_transfer_units",

        "recommendation_reason"

    ]])

    download_report(

        transfers,

        "store_transfer_candidates.csv",

        "transfer_download"

    )

    st.warning(
        "Verify physical storage, transport costs "
        "and operational constraints before transfers."
    )


# ==================================================
# PAGE 9: RECOVERY LAB
# ==================================================

elif page == "Recovery Lab":

    st.title("Financial Recovery Lab")

    st.caption(
        "Simulate recovery strategies before "
        "committing to inventory decisions."
    )

    candidates = filtered.sort_values(

        "priority_index",

        ascending=False

    )

    search = st.text_input(

        "Search Product",

        key="recovery_search"

    )

    candidates = search_inventory(
        candidates, search
    )

    if candidates.empty:

        st.warning("No matching products.")

        st.stop()

    index = st.selectbox(

        "Choose Inventory Record",

        candidates.index,

        format_func=lambda i: (

            f"{candidates.loc[i, 'product_id']} | "

            f"{candidates.loc[i, 'store_id']}"

        ),

        key=f"recovery_product_{version}"

    )

    product = candidates.loc[index]

    st.subheader(
        str(product["product_name"])
    )

    a, b, c = st.columns(3)

    a.metric(
        "Available Stock",
        f"{product['stock_on_hand']:,.0f}"
    )

    b.metric(
        "Unit Cost",
        money(product["unit_cost"])
    )

    c.metric(
        "Original Selling Price",
        money(product["selling_price"])
    )

    default_discount = product[
        "suggested_discount_percent"
    ]

    if pd.isna(default_discount):

        default_discount = 0

    default_discount = max(

        0,

        min(100, int(default_discount))

    )

    left, right = st.columns(2)

    with left:

        discount = st.slider(

            "Proposed Discount (%)",

            0, 100, default_discount,

            key=f"discount_{version}_{index}"

        )

    with right:

        sell_through = st.slider(

            "Assumed Sell-Through (%)",

            0, 100, 70

        )

    result = simulate_recovery(

        float(product["stock_on_hand"]),

        float(product["unit_cost"]),

        float(product["selling_price"]),

        discount,

        sell_through

    )

    a, b, c = st.columns(3)

    a.metric(
        "Discounted Selling Price",
        money(result["discounted_price"])
    )

    b.metric(
        "Scenario Revenue",
        money(result["revenue"])
    )

    c.metric(
        "Gross Profit / Loss",
        money(result["gross_profit"])
    )

    a, b, c = st.columns(3)

    a.metric(
        "Units Sold",
        result["units_sold"]
    )

    b.metric(
        "Inventory Cost Released",
        money(result["capital_released"])
    )

    c.metric(
        "Remaining Tied-Up Capital",
        money(result["remaining_capital"])
    )

    if result["below_cost"]:

        st.error(
            "Discounted selling price is below unit cost."
        )

    else:

        st.success(
            "Discounted selling price covers unit cost."
        )

    break_even = result["break_even_discount"]

    if break_even is not None:

        st.write(
            f"**Break-even discount:** "
            f"{break_even:.2f}%"
        )

    scenarios = pd.DataFrame([

        simulate_recovery(

            float(product["stock_on_hand"]),

            float(product["unit_cost"]),

            float(product["selling_price"]),

            d,

            sell_through

        )

        for d in range(0, 101, 10)

    ])

    fig = px.line(

        scenarios,

        x="discount_percent",

        y=["revenue", "gross_profit"],

        markers=True,

        title="Financial Impact of Discount Strategies"

    )

    show_chart(fig)

    st.subheader("Profit sensitivity")
    import plotly.graph_objects as go
    levels = list(range(0, 101, 10))
    z = [[simulate_recovery(float(product["stock_on_hand"]), float(product["unit_cost"]), float(product["selling_price"]), d, q)["gross_profit"] for d in levels] for q in levels]
    heat = go.Figure(go.Heatmap(x=levels,y=levels,z=z,colorscale="RdBu",zmid=0))
    heat.update_layout(title="Gross profit by discount and sell-through",xaxis_title="Discount (%)",yaxis_title="Assumed sell-through (%)")
    show_chart(heat)
    st.subheader("Scenario Comparison")

    show_table(scenarios[[

        "discount_percent",

        "discounted_price",

        "units_sold",

        "revenue",

        "gross_profit",

        "capital_released"

    ]])

    st.caption(
        "Sell-through is a user-defined assumption, "
        "not a predicted demand response. Operating "
        "expenses and taxes are excluded."
    )

    download_report(

        pd.DataFrame([result]),

        "recovery_scenario.csv",

        "recovery_download"

    )


# ==================================================
# PAGE 10: MARKDOWN OPTIMIZER
# ==================================================

elif page == "What-If Studio":

    show_scenario_dashboard(filtered)


elif page == "Markdown Optimizer":

    show_markdown_dashboard(filtered)


# ==================================================
# PAGE 11: AI COPILOT
# ==================================================

# ==================================================
# PAGE 12: ACTION TRACKER
# ==================================================

elif page == "Action Tracker":

    if custom_mode:

        st.warning(
            "Custom dataset actions are isolated to "
            "this uploaded analysis. This temporary "
            "workspace cannot currently be reopened "
            "after the session ends."
        )

    show_tracker_dashboard(

        filtered,

        dataset_id=dataset_id

    )


# ==================================================
# PAGE 13: PROFESSIONAL REPORT CENTER
# ==================================================

elif page == "Report Center":

    if custom_mode:

        st.caption(
            "Included ML evaluation metrics describe "
            "the original training dataset, not "
            "the uploaded dataset."
        )

    show_report_dashboard(

        filtered,

        metrics,

        dataset_id=dataset_id

    )


# ==================================================
# PAGE 14: UNIVERSAL DATASET UPLOAD
# ==================================================

elif page == "Universal Upload":

    show_universal_upload()


# ==================================================
# PAGE 15: DATA AND REPORTS
# ==================================================

elif page == "Data & Reports":

    st.title("Data & Reports")

    st.caption(
        "Manage datasets, analyze your inventory "
        "and export intelligence reports."
    )

    upload_tab, report_tab, model_tab = st.tabs([

        "Analyze Your Data",

        "Inventory Reports",

        "Model Documentation"

    ])

    # ==============================================
    # STANDARD DATA UPLOAD
    # ==============================================

    with upload_tab:

        st.subheader("Active Dataset")

        if custom_mode:

            st.success(
                "Customer-uploaded dataset is active."
            )

            for name in st.session_state.get(

                "uploaded_filenames", []

            ):

                st.write(name)

        else:

            st.info(
                "Original retail demonstration dataset "
                "is active."
            )

            st.markdown(
                "[Original dataset source]"
                "(https://data.mendeley.com/"
                "datasets/27x8mjm8k4/1)"
            )

        a, b, c = st.columns(3)

        a.metric(
            "Inventory Records",
            f"{len(df):,}"
        )

        b.metric(
            "Unique Products",
            f"{df['product_id'].nunique():,}"
        )

        c.metric(
            "Stores",
            df["store_id"].nunique()
        )

        st.divider()

        st.subheader(
            "Choose an Upload Method"
        )

        st.info(
            "If your files use different column names, "
            "select Universal Upload from the top navigation. "
            "The standard upload below requires the "
            "original dataset schema."
        )

        with st.expander(
            "Required Dataset Format"
        ):

            from src.pipeline import (

                SALES_COLUMNS,

                INVENTORY_COLUMNS

            )

            st.write("**Required sales columns**")

            st.code(

                "\n".join(SALES_COLUMNS),

                language="text"

            )

            st.write(
                "**Required inventory columns**"
            )

            st.code(

                "\n".join(INVENTORY_COLUMNS),

                language="text"

            )

            st.caption(
                "At least 90 calendar days of sales "
                "history are required. Dates should "
                "use YYYY-MM-DD format. Is Return "
                "should use 0 for sales and 1 for returns."
            )

            st.download_button(

                "Download Sales CSV Template",

                pd.DataFrame(

                    columns=SALES_COLUMNS

                ).to_csv(index=False),

                file_name="sales_template.csv",

                mime="text/csv"

            )

            st.download_button(

                "Download Inventory CSV Template",

                pd.DataFrame(

                    columns=INVENTORY_COLUMNS

                ).to_csv(index=False),

                file_name="inventory_template.csv",

                mime="text/csv"

            )

        left, right = st.columns(2)

        with left:

            sales_file = st.file_uploader(

                "Upload Sales Transactions",

                type=["csv", "xlsx"],

                key="sales_upload"

            )

        with right:

            inventory_file = st.file_uploader(

                "Upload Inventory Records",

                type=["csv", "xlsx"],

                key="inventory_upload"

            )

        if sales_file is not None:

            st.caption(
                f"Sales file: {sales_file.name}"
            )

        if inventory_file is not None:

            st.caption(
                f"Inventory file: {inventory_file.name}"
            )

        analyze = st.button(

            "Run Inventory Intelligence",

            type="primary",

            use_container_width=True,

            disabled=(

                sales_file is None

                or inventory_file is None

            )

        )

        if analyze:

            try:

                with st.spinner(
                    "Validating datasets and generating "
                    "inventory intelligence..."
                ):

                    sales = read_uploaded_file(
                        sales_file
                    )

                    inventory = read_uploaded_file(
                        inventory_file
                    )

                    result = run_pipeline(
                        sales, inventory
                    )

                    if result.empty:

                        raise ValueError(
                            "No eligible inventory records "
                            "were found."
                        )

                    st.session_state[
                        "custom_inventory"
                    ] = result

                    st.session_state[
                        "custom_dataset_id"
                    ] = (
                        "custom-" + uuid.uuid4().hex
                    )

                    st.session_state[
                        "uploaded_filenames"
                    ] = [

                        sales_file.name,

                        inventory_file.name

                    ]

                    reset_filters()

                st.rerun()

            except Exception as error:

                st.error(
                    f"Analysis failed: {error}"
                )

        if custom_mode:

            st.warning(
                "The pretrained model has not been "
                "validated on your uploaded dataset."
            )

        st.caption(
            "Uploaded analysis is held in the current "
            "session and does not overwrite demo data."
        )

    # ==============================================
    # INVENTORY REPORTS
    # ==============================================

    with report_tab:

        st.subheader(
            "Analyzed Inventory Dataset"
        )

        st.write(

            "**Analysis date:**",

            df["analysis_date"].iloc[0]

        )

        st.write(
            f"Filtered records: {len(filtered):,}"
        )

        show_table(filtered.head(100))

        download_report(

            filtered,

            "deadstock_intelligence_report.csv",

            "full_report"

        )

        download_report(

            df,

            "complete_inventory_analysis.csv",

            "complete_report"

        )

        if not filtered.empty:

            summary = calculate_financial_summary(
                filtered
            )

            summary_df = pd.DataFrame([
                summary
            ])

            st.subheader("Financial Summary")

            show_table(summary_df)

            download_report(

                summary_df,

                "financial_summary.csv",

                "financial_download"

            )

        st.info(
            "Open Report Center for formatted "
            "PDF and Excel business reports."
        )

    # ==============================================
    # MODEL DOCUMENTATION
    # ==============================================

    with model_tab:

        st.subheader(
            "Machine Learning Documentation"
        )

        st.write(

            "**Selected Algorithm:**",

            metrics["best_model"]

        )

        st.write(
            "**Prediction Horizon:** 30 days"
        )

        st.write(

            "**Training Observations:**",

            f"{metrics['training_records']:,}"

        )

        st.write(

            "**Validation Observations:**",

            f"{metrics['validation_records']:,}"

        )

        st.write(

            "**Test Observations:**",

            f"{metrics['testing_records']:,}"

        )

        st.write(
            "**Evaluation Method:** "
            "Chronological train-validation-test split."
        )

        threshold = metrics.get(

            "decision_threshold", 0.50

        )

        st.write(

            "**Decision Threshold:**",

            f"{threshold:.0%}"

        )

        st.subheader("Model Features")

        show_table(

            pd.DataFrame({

                "Feature": metrics["features"]

            })

        )

        st.subheader("Evaluation Metrics")

        st.json(metrics["test_metrics"])

        st.download_button(

            "Download ML Evaluation Report",

            json.dumps(metrics, indent=4),

            file_name="model_metrics.json",

            mime="application/json"

        )


# ==================================================
# APPLICATION FOOTER
# ==================================================

st.divider()

st.caption(
    "DeadStock Detective | "
    "AI-Powered Inventory Intelligence "
    "& Financial Recovery System"
)
