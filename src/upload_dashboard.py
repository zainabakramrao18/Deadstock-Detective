
import hashlib
import uuid
from io import BytesIO

import pandas as pd
import streamlit as st

from src.pipeline import (
    run_pipeline,
    SALES_COLUMNS,
    INVENTORY_COLUMNS
)

from src.universal_upload import (
    SALES_ESSENTIAL,
    INVENTORY_ESSENTIAL,
    detect_columns,
    assess_data_quality,
    prepare_universal_datasets
)


# ==================================================
# FILE READING
# ==================================================

@st.cache_data(show_spinner=False)
def read_universal_file(
    file_bytes,
    filename,
    sheet_name=None
):

    buffer = BytesIO(file_bytes)

    if filename.lower().endswith(".csv"):

        try:

            data = pd.read_csv(
                buffer,
                sep=None,
                engine="python",
                dtype=str,
                encoding="utf-8-sig"
            )

        except UnicodeDecodeError:

            buffer.seek(0)

            data = pd.read_csv(
                buffer,
                sep=None,
                engine="python",
                dtype=str,
                encoding="cp1252"
            )

    elif filename.lower().endswith(".xlsx"):

        data = pd.read_excel(
            buffer,
            sheet_name=sheet_name or 0,
            dtype=str,
            engine="openpyxl"
        )

    else:

        raise ValueError(
            "Only CSV and XLSX files are supported."
        )

    data.columns = [
        str(column).strip()
        for column in data.columns
    ]

    if data.columns.duplicated().any():

        raise ValueError(
            "Duplicate column names were detected."
        )

    if data.empty:

        raise ValueError(
            "The uploaded file is empty."
        )

    return data


def choose_excel_sheet(
    uploaded_file,
    key
):

    if not uploaded_file.name.lower().endswith(
        ".xlsx"
    ):

        return None

    workbook = pd.ExcelFile(
        BytesIO(uploaded_file.getvalue()),
        engine="openpyxl"
    )

    try:

        names = workbook.sheet_names

    finally:

        workbook.close()

    return st.selectbox(
        "Select Excel Worksheet",
        names,
        key=key
    )


# ==================================================
# QUALITY DISPLAY
# ==================================================

def show_quality_report(
    df,
    title
):

    quality = assess_data_quality(df)

    st.subheader(title)

    a, b, c = st.columns(3)

    a.metric(
        "Rows",
        f"{quality['rows']:,}"
    )

    b.metric(
        "Columns",
        quality["columns"]
    )

    c.metric(
        "Structural Quality",
        f"{quality['quality_score']:.1f}%"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Completeness",
        f"{quality['completeness']:.1f}%"
    )

    b.metric(
        "Missing Cells",
        f"{quality['missing_cells']:,}"
    )

    c.metric(
        "Identical Rows",
        f"{quality['duplicate_rows']:,}"
    )

    st.progress(
        quality["quality_score"] / 100
    )

    st.caption(
        "Structural quality combines cell completeness "
        "and exact-row uniqueness. It does not measure "
        "financial accuracy or business validity."
    )

    if quality["duplicate_rows"] > 0:

        st.warning(
            "Identical rows were detected. They may be "
            "duplicates or legitimate repeated transactions. "
            "Review before removing them."
        )

    with st.expander(
        f"{title}: Column Quality Details"
    ):

        st.dataframe(
            quality["column_details"],
            hide_index=True,
            use_container_width=True
        )

    with st.expander(
        f"{title}: Raw Data Preview"
    ):

        st.dataframe(
            df.head(30),
            hide_index=True,
            use_container_width=True
        )


# ==================================================
# COLUMN MAPPING INTERFACE
# ==================================================

def show_mapping_interface(
    df,
    dataset_type,
    file_signature
):

    if dataset_type == "sales":

        required = list(SALES_COLUMNS) + ["Sales Amount", "Cogs"]

        essential = SALES_ESSENTIAL + [
            "Sales Amount",
            "Cogs"
        ]

    else:

        required = list(INVENTORY_COLUMNS)

        essential = INVENTORY_ESSENTIAL

    auto_mapping, detection = detect_columns(
        df,
        dataset_type
    )

    essential_detected = sum(

        auto_mapping.get(field) is not None

        for field in essential

    )

    a, b = st.columns(2)

    a.metric(
        "Automatically Matched Fields",
        f"{sum(v is not None for v in auto_mapping.values())}"
        f"/{len(required)}"
    )

    b.metric(
        "Essential Fields Detected",
        f"{essential_detected}/{len(essential)}"
    )

    with st.expander(
        "Automatic Detection Results"
    ):

        st.dataframe(
            detection,
            hide_index=True,
            use_container_width=True
        )

        st.caption(
            "Match confidence is a string-matching "
            "similarity score, not a calibrated AI probability."
        )

    st.write(
        "Review every mapping. Required fields "
        "are marked with an asterisk."
    )

    options = [None] + list(df.columns)

    mapping = {}

    for position in range(
        0, len(required), 2
    ):

        columns = st.columns(2)

        for offset in range(2):

            index = position + offset

            if index >= len(required):
                continue

            field = required[index]

            suggested = auto_mapping.get(field)

            default_index = (

                options.index(suggested)

                if suggested in options

                else 0

            )

            label = field

            if field in essential:

                label += " *"

            with columns[offset]:

                mapping[field] = st.selectbox(

                    label,

                    options,

                    index=default_index,

                    format_func=lambda value: (
                        "Not mapped"
                        if value is None
                        else str(value)
                    ),

                    key=(
                        f"universal_{dataset_type}_"
                        f"{file_signature}_{index}"
                    )

                )

    missing = [

        field

        for field in essential

        if mapping.get(field) is None

    ]

    if missing:

        st.error(
            "Missing essential mappings: "
            + ", ".join(missing)
        )

    else:

        st.success(
            "All essential fields have been mapped."
        )

    used = [

        value

        for value in mapping.values()

        if value is not None

    ]

    if len(used) != len(set(used)):

        st.error(
            "A source column is mapped more than once. "
            "Correct duplicate mappings before continuing."
        )

    return mapping


# ==================================================
# MAIN UPLOAD WORKSPACE
# ==================================================

def show_universal_upload():

    st.title("Universal Dataset Upload")

    st.caption(
        "Upload, map, validate and analyze "
        "your own retail inventory datasets."
    )

    st.info(
        "Supports CSV and Excel datasets with different "
        "column names. Essential inventory, sales and "
        "financial information must still be available."
    )

    # ==========================================
    # STEP 1: UPLOAD FILES
    # ==========================================

    st.header("1. Upload Your Datasets")

    left, right = st.columns(2)

    with left:

        sales_file = st.file_uploader(

            "Sales Transactions",

            type=["csv", "xlsx"],

            key="universal_sales_file"

        )

    with right:

        inventory_file = st.file_uploader(

            "Inventory Records",

            type=["csv", "xlsx"],

            key="universal_inventory_file"

        )

    if sales_file is None or inventory_file is None:

        st.info(
            "Upload both files to begin."
        )

        return

    try:

        with left:

            sales_sheet = choose_excel_sheet(
                sales_file,
                "universal_sales_sheet"
            )

        with right:

            inventory_sheet = choose_excel_sheet(
                inventory_file,
                "universal_inventory_sheet"
            )

        sales_raw = read_universal_file(

            sales_file.getvalue(),

            sales_file.name,

            sales_sheet

        )

        inventory_raw = read_universal_file(

            inventory_file.getvalue(),

            inventory_file.name,

            inventory_sheet

        )

    except Exception as error:

        st.error(
            f"Unable to read uploaded files: {error}"
        )

        return

    sales_signature = hashlib.sha256(

        sales_file.getvalue()

        + str(sales_sheet).encode()

    ).hexdigest()[:16]

    inventory_signature = hashlib.sha256(

        inventory_file.getvalue()

        + str(inventory_sheet).encode()

    ).hexdigest()[:16]

    st.success(
        "Both datasets loaded successfully."
    )

    st.divider()

    # ==========================================
    # STEP 2: DATA QUALITY
    # ==========================================

    st.header("2. Data Quality Assessment")

    sales_quality, inventory_quality = st.tabs([

        "Sales Dataset Quality",

        "Inventory Dataset Quality"

    ])

    with sales_quality:

        show_quality_report(
            sales_raw,
            "Sales Dataset"
        )

    with inventory_quality:

        show_quality_report(
            inventory_raw,
            "Inventory Dataset"
        )

    st.divider()

    # ==========================================
    # STEP 3: COLUMN MAPPING
    # ==========================================

    st.header("3. Intelligent Column Mapping")

    sales_tab, inventory_tab = st.tabs([

        "Map Sales Columns",

        "Map Inventory Columns"

    ])

    with sales_tab:

        sales_mapping = show_mapping_interface(

            sales_raw,

            "sales",

            sales_signature

        )

    with inventory_tab:

        inventory_mapping = show_mapping_interface(

            inventory_raw,

            "inventory",

            inventory_signature

        )

    st.divider()

    # ==========================================
    # STEP 4: STANDARDIZATION OPTIONS
    # ==========================================

    st.header("4. Data Standardization Settings")

    date_format = st.radio(

        "Date Interpretation",

        [

            "Month first (MM/DD/YYYY)",

            "Day first (DD/MM/YYYY)"

        ],

        horizontal=True

    )

    dayfirst = date_format.startswith(
        "Day first"
    )

    st.caption(
        "ISO dates such as 2026-04-24 are recommended. "
        "Select the correct convention for ambiguous dates."
    )

    positive_sales_only = st.checkbox(

        "My sales file contains only non-return sales",

        value=False,

        help=(
            "Use this only if your file does not contain "
            "returns and has no return indicator column."
        )

    )

    allow_open_ended = st.checkbox(

        "Inventory records without an end-date column "
        "remain valid until replaced",

        value=False

    )

    remove_sales_duplicates = st.checkbox(

        "Remove identical mapped sales rows",

        value=False

    )

    remove_inventory_duplicates = st.checkbox(

        "Remove identical mapped inventory rows",

        value=False

    )

    st.warning(
        "Duplicate removal is optional because "
        "identical sales rows may represent separate "
        "legitimate transactions."
    )

    confirmed = st.checkbox(

        "I have reviewed the column mappings, "
        "date format and data assumptions."

    )

    signature = (

        sales_signature,

        inventory_signature,

        tuple(sales_mapping.items()),

        tuple(inventory_mapping.items()),

        dayfirst,

        positive_sales_only,

        allow_open_ended,

        remove_sales_duplicates,

        remove_inventory_duplicates

    )

    st.divider()

    # ==========================================
    # STEP 5: VALIDATE
    # ==========================================

    st.header("5. Validate and Standardize")

    if st.button(

        "Validate and Prepare Datasets",

        type="primary",

        use_container_width=True,

        disabled=not confirmed

    ):

        st.session_state.pop(
            "universal_prepared",
            None
        )

        try:

            with st.spinner(
                "Validating and standardizing datasets..."
            ):

                prepared = prepare_universal_datasets(

                    sales_raw=sales_raw,

                    inventory_raw=inventory_raw,

                    sales_mapping=sales_mapping,

                    inventory_mapping=inventory_mapping,

                    dayfirst=dayfirst,

                    positive_sales_only=(
                        positive_sales_only
                    ),

                    allow_open_ended=allow_open_ended,

                    remove_sales_duplicates=(
                        remove_sales_duplicates
                    ),

                    remove_inventory_duplicates=(
                        remove_inventory_duplicates
                    )

                )

                st.session_state[
                    "universal_prepared"
                ] = (
                    signature,
                    prepared
                )

            st.success(
                "Dataset validation completed successfully."
            )

        except Exception as error:

            st.error(
                f"Validation failed: {error}"
            )

    stored = st.session_state.get(
        "universal_prepared"
    )

    if (
        stored is None
        or stored[0] != signature
        or not confirmed
    ):

        return

    prepared = stored[1]

    validation = prepared["validation"]

    a, b, c = st.columns(3)

    a.metric(
        "Sales Records",
        f"{validation['sales_records']:,}"
    )

    b.metric(
        "Active Inventory Records",
        f"{validation['active_inventory_records']:,}"
    )

    c.metric(
        "Sales History",
        f"{validation['sales_history_days']} days"
    )

    a, b, c = st.columns(3)

    a.metric(
        "Matched Product-Store Keys",
        f"{validation['matched_product_store_keys']:,}"
    )

    b.metric(
        "Inventory Keys Seen in Sales",
        f"{validation['inventory_match_percentage']:.1f}%"
    )

    c.metric(
        "Analysis Date",
        validation["analysis_date"]
    )

    for warning in validation["warnings"]:

        st.warning(warning)

    with st.expander(
        "Standardization Decisions and Assumptions"
    ):

        for note in prepared[
            "standardization_notes"
        ]:

            st.write("- " + note)

    # ==========================================
    # STEP 6: STANDARDIZED DATA PREVIEW
    # ==========================================

    st.header("6. Standardized Dataset Preview")

    sales_preview, inventory_preview = st.tabs([

        "Standardized Sales",

        "Standardized Inventory"

    ])

    with sales_preview:

        st.dataframe(

            prepared["sales"].head(30),

            hide_index=True,

            use_container_width=True

        )

        st.download_button(

            "Download Standardized Sales CSV",

            prepared["sales"].to_csv(
                index=False
            ),

            file_name="standardized_sales.csv",

            mime="text/csv"

        )

    with inventory_preview:

        st.dataframe(

            prepared["inventory"].head(30),

            hide_index=True,

            use_container_width=True

        )

        st.download_button(

            "Download Standardized Inventory CSV",

            prepared["inventory"].to_csv(
                index=False
            ),

            file_name="standardized_inventory.csv",

            mime="text/csv"

        )

    st.divider()

    # ==========================================
    # STEP 7: RUN COMPLETE ANALYSIS
    # ==========================================

    st.header("7. Run Inventory Intelligence")

    st.warning(
        "The existing machine learning model was "
        "trained on the original retail dataset. "
        "Predictions on new industries are exploratory "
        "until independently validated."
    )

    if st.button(

        "Analyze My Inventory",

        type="primary",

        use_container_width=True

    ):

        try:

            with st.spinner(
                "Running the inventory intelligence pipeline..."
            ):

                result = run_pipeline(

                    prepared["sales"].copy(),

                    prepared["inventory"].copy()

                )

                if result.empty:

                    raise ValueError(
                        "No eligible inventory records "
                        "were produced."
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

                st.session_state[
                    "dataset_version"
                ] = (

                    st.session_state.get(
                        "dataset_version",
                        0
                    ) + 1

                )

                for key in [

                    "markdown_results",

                    "markdown_settings",

                    "generated_pdf",

                    "generated_excel",

                    "universal_prepared"

                ]:

                    st.session_state.pop(
                        key, None
                    )

                st.session_state[
                    "universal_analysis_complete"
                ] = True

            st.rerun()

        except Exception as error:

            st.error(
                f"Inventory analysis failed: {error}"
            )
