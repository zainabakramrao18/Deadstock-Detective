
import re
from difflib import SequenceMatcher

import numpy as np
import pandas as pd

from src.pipeline import (
    SALES_COLUMNS,
    INVENTORY_COLUMNS
)


# ==================================================
# COLUMN ALIASES
# ==================================================

COMMON_ALIASES = {

    "Product No": [
        "sku",
        "sku id",
        "product id",
        "product code",
        "item id",
        "item code",
        "item number",
        "product number",
        "stock code",
        "article number",
        "barcode"
    ],

    "Product Description": [
        "product name",
        "item name",
        "description",
        "item description",
        "product title",
        "article description",
        "name"
    ],

    "Store": [
        "store id",
        "store code",
        "branch",
        "branch id",
        "warehouse",
        "warehouse id",
        "location",
        "location id",
        "outlet",
        "shop id"
    ],

    "Supplier": [
        "supplier name",
        "supplier id",
        "vendor",
        "vendor name",
        "manufacturer"
    ],

    "Product Division": [
        "division",
        "department",
        "business unit"
    ],

    "Product Category": [
        "category",
        "product group",
        "item category",
        "category name"
    ],

    "Product Subcategory": [
        "subcategory",
        "sub category",
        "subgroup",
        "product sub category"
    ],

    "Product Segment": [
        "segment",
        "item segment",
        "product segment"
    ],

    "Sales Channel": [
        "channel",
        "distribution channel",
        "selling channel"
    ]

}


SALES_ALIASES = {

    **COMMON_ALIASES,

    "Transaction Date": [
        "date",
        "sales date",
        "sale date",
        "order date",
        "invoice date",
        "purchase date",
        "transaction timestamp",
        "timestamp"
    ],

    "Qty Sold": [
        "quantity",
        "quantity sold",
        "units sold",
        "sales quantity",
        "sold quantity",
        "qty",
        "sales units"
    ],

    "Sales Amount": [
        "revenue",
        "total sales",
        "sales value",
        "net sales",
        "total amount",
        "transaction amount",
        "line total"
    ],

    "Cogs": [
        "cost of goods sold",
        "total cost",
        "sales cost",
        "cost of sales"
    ],

    "Is Return": [
        "return flag",
        "returned",
        "is returned",
        "return indicator",
        "return status"
    ],

    "Reason of Return": [
        "return reason",
        "reason for return"
    ],

    "Sales Type": [
        "transaction type",
        "order type",
        "sale type"
    ],

    "Number of Transactions": [
        "transaction count",
        "transactions",
        "number of orders",
        "order count"
    ]

}


INVENTORY_ALIASES = {

    **COMMON_ALIASES,

    "Start Date": [
        "inventory date",
        "snapshot date",
        "stock date",
        "record date",
        "valid from",
        "effective date",
        "date"
    ],

    "End Date": [
        "valid to",
        "expiry date of record",
        "record end date",
        "effective end date"
    ],

    "Qty on hand": [
        "stock",
        "stock quantity",
        "stock on hand",
        "quantity on hand",
        "available quantity",
        "inventory quantity",
        "current stock",
        "on hand",
        "available stock",
        "quantity",
        "qty"
    ],

    "Stock Unit Cost Price": [
        "unit cost",
        "cost price",
        "purchase price",
        "unit purchase cost",
        "cost per unit",
        "average cost",
        "unit cost price"
    ],

    "Stock Unit Selling Price": [
        "selling price",
        "unit selling price",
        "retail price",
        "sale price",
        "unit price",
        "list price"
    ],

    "Cost of Stocks": [
        "inventory cost",
        "stock cost",
        "total stock cost",
        "inventory value",
        "total inventory cost"
    ],

    "Stocks Selling Amount": [
        "stock retail value",
        "inventory retail value",
        "potential revenue",
        "total selling value"
    ],

    "Stock Status": [
        "inventory status",
        "stock condition",
        "status"
    ],

    "Store Type": [
        "location type",
        "branch type",
        "outlet type",
        "warehouse type"
    ]

}


SALES_ESSENTIAL = [
    "Transaction Date",
    "Product No",
    "Store",
    "Qty Sold"
]


INVENTORY_ESSENTIAL = [
    "Start Date",
    "Product No",
    "Store",
    "Qty on hand",
    "Stock Unit Cost Price",
    "Stock Unit Selling Price"
]


# ==================================================
# COLUMN DETECTION
# ==================================================

def normalize_column(name):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(name).lower().strip()
    )


def detect_columns(
    df,
    dataset_type
):

    if dataset_type == "sales":

        required = SALES_COLUMNS + ["Sales Amount", "Cogs"]
        aliases = SALES_ALIASES

    elif dataset_type == "inventory":

        required = INVENTORY_COLUMNS
        aliases = INVENTORY_ALIASES

    else:

        raise ValueError(
            "Invalid dataset type."
        )

    columns = list(df.columns)

    candidates = []

    for target in required:

        target_normalized = normalize_column(
            target
        )

        target_aliases = [
            normalize_column(alias)
            for alias in aliases.get(target, [])
        ]

        for source in columns:

            source_normalized = normalize_column(
                source
            )

            if source_normalized == target_normalized:

                score = 1.0
                method = "Exact Match"

            elif source_normalized in target_aliases:

                score = 0.95
                method = "Known Alias"

            else:

                possible = [
                    target_normalized
                ] + target_aliases

                score = max(
                    SequenceMatcher(
                        None,
                        source_normalized,
                        value
                    ).ratio()
                    for value in possible
                )

                method = "Similarity Match"

                if score < 0.86:
                    continue

            candidates.append({
                "target": target,
                "source": source,
                "confidence": score,
                "method": method
            })

    candidates.sort(
        key=lambda item: item["confidence"],
        reverse=True
    )

    mapping = {
        target: None
        for target in required
    }

    used_sources = set()

    details = {}

    for candidate in candidates:

        target = candidate["target"]
        source = candidate["source"]

        if mapping[target] is not None:
            continue

        if source in used_sources:
            continue

        mapping[target] = source

        used_sources.add(source)

        details[target] = candidate

    results = []

    for target in required:

        item = details.get(target)

        results.append({

            "Required Field": target,

            "Detected Column": (
                item["source"]
                if item else "Not Detected"
            ),

            "Match Confidence": (
                round(
                    item["confidence"] * 100,
                    1
                )
                if item else 0
            ),

            "Detection Method": (
                item["method"]
                if item else "Manual Mapping Required"
            )

        })

    return mapping, pd.DataFrame(results)


# ==================================================
# RAW DATA QUALITY ASSESSMENT
# ==================================================

def assess_data_quality(df):

    rows = len(df)
    columns = len(df.columns)

    total_cells = rows * columns

    missing_cells = int(
        df.isna().sum().sum()
    )

    duplicate_rows = int(
        df.duplicated().sum()
    )

    completeness = (

        100 * (
            1 - missing_cells / total_cells
        )

        if total_cells else 0

    )

    uniqueness = (

        100 * (
            1 - duplicate_rows / rows
        )

        if rows else 0

    )

    quality_score = (

        0.75 * completeness
        + 0.25 * uniqueness

    )

    column_details = pd.DataFrame({

        "Column": df.columns,

        "Data Type": [
            str(dtype)
            for dtype in df.dtypes
        ],

        "Missing Values": [
            int(df[column].isna().sum())
            for column in df.columns
        ],

        "Missing Percentage": [
            round(
                df[column].isna().mean() * 100,
                2
            )
            if rows else 0
            for column in df.columns
        ],

        "Unique Values": [
            int(df[column].nunique())
            for column in df.columns
        ]

    })

    return {

        "rows": rows,

        "columns": columns,

        "missing_cells": missing_cells,

        "duplicate_rows": duplicate_rows,

        "completeness": round(
            completeness, 2
        ),

        "uniqueness": round(
            uniqueness, 2
        ),

        "quality_score": round(
            quality_score, 2
        ),

        "column_details": column_details

    }


# ==================================================
# STANDARDIZATION HELPERS
# ==================================================

def clean_numeric(series):

    if pd.api.types.is_numeric_dtype(series):

        return pd.to_numeric(
            series,
            errors="coerce"
        ).replace(
            [np.inf, -np.inf],
            np.nan
        )

    cleaned = (
        series.astype("string")
        .str.strip()
        .str.replace(
            r"^\((.*)\)$",
            r"-\1",
            regex=True
        )
        .str.replace(
            r"[$€£₹,\s]",
            "",
            regex=True
        )
    )

    return pd.to_numeric(
        cleaned,
        errors="coerce"
    ).replace(
        [np.inf, -np.inf],
        np.nan
    )


def clean_dates(
    series,
    dayfirst=False
):

    if pd.api.types.is_datetime64_any_dtype(
        series
    ):

        return pd.to_datetime(
            series,
            errors="coerce",
            utc=True
        ).dt.tz_convert(None).dt.normalize()

    cleaned = (
        series.astype("string")
        .str.strip()
    )

    cleaned = cleaned.replace(
        "9999-12-31",
        "2262-04-11"
    )

    return pd.to_datetime(
        cleaned,
        format="mixed",
        errors="coerce",
        dayfirst=dayfirst,
        utc=True
    ).dt.tz_convert(None).dt.normalize()


def clean_text(series):

    return (
        series.astype("string")
        .str.strip()
        .replace("", pd.NA)
    )


def clean_return_flags(series):

    normalized = (
        series.astype("string")
        .str.strip()
        .str.lower()
    )

    return normalized.map({

        "0": 0,
        "0.0": 0,
        "false": 0,
        "no": 0,
        "n": 0,
        "sale": 0,
        "sold": 0,
        "not returned": 0,

        "1": 1,
        "1.0": 1,
        "true": 1,
        "yes": 1,
        "y": 1,
        "return": 1,
        "returned": 1,
        "refund": 1

    })


def validate_mapping(
    mapping,
    essential
):

    missing = [

        field

        for field in essential

        if mapping.get(field) is None

    ]

    if missing:

        raise ValueError(
            "Essential fields are not mapped: "
            + ", ".join(missing)
        )

    mapped_sources = [

        source

        for source in mapping.values()

        if source is not None

    ]

    if len(mapped_sources) != len(
        set(mapped_sources)
    ):

        raise ValueError(
            "A source column has been assigned "
            "to multiple required fields."
        )


def create_mapped_dataframe(
    raw,
    mapping
):

    result = pd.DataFrame(
        index=raw.index
    )

    for target, source in mapping.items():

        if source is not None:

            if source not in raw.columns:

                raise ValueError(
                    f"Column not found: {source}"
                )

            result[target] = raw[source]

    return result


def require_valid(
    df,
    columns,
    dataset_name
):

    for column in columns:

        invalid = int(
            df[column].isna().sum()
        )

        if invalid:

            raise ValueError(
                f"{dataset_name}: '{column}' contains "
                f"{invalid:,} missing or invalid values. "
                "Correct these records before analysis."
            )


# ==================================================
# INVENTORY STANDARDIZATION
# ==================================================

def standardize_inventory(
    raw,
    mapping,
    dayfirst=False,
    allow_open_ended=False,
    remove_duplicates=False
):

    validate_mapping(
        mapping,
        INVENTORY_ESSENTIAL
    )

    data = create_mapped_dataframe(
        raw,
        mapping
    )

    notes = []

    if remove_duplicates:

        before = len(data)

        data = data.drop_duplicates().copy()

        notes.append(
            f"Removed {before - len(data):,} "
            "identical inventory rows."
        )

    data["Start Date"] = clean_dates(
        data["Start Date"],
        dayfirst
    )

    if "End Date" not in data.columns:

        if not allow_open_ended:

            raise ValueError(
                "Inventory End Date is missing. "
                "Map an end date or confirm that "
                "the records remain valid until replaced."
            )

        data["End Date"] = pd.Timestamp(
            "2262-04-11"
        )

        notes.append(
            "Missing inventory end-date column "
            "treated as open-ended by user confirmation."
        )

    else:

        data["End Date"] = clean_dates(
            data["End Date"],
            dayfirst
        )

    numeric_fields = [
        "Qty on hand",
        "Stock Unit Cost Price",
        "Stock Unit Selling Price"
    ]

    for column in numeric_fields:

        data[column] = clean_numeric(
            data[column]
        )

    for column in [
        "Product No",
        "Store"
    ]:

        data[column] = clean_text(
            data[column]
        )

    require_valid(
        data,
        INVENTORY_ESSENTIAL + ["End Date"],
        "Inventory"
    )

    if (
        data[numeric_fields] < 0
    ).any().any():

        raise ValueError(
            "Inventory quantities, costs and "
            "selling prices cannot be negative."
        )

    if (
        data["End Date"]
        < data["Start Date"]
    ).any():

        raise ValueError(
            "Inventory end dates cannot precede "
            "their start dates."
        )

    defaults = {

        "Supplier": "Unknown",

        "Product Division": "Unclassified",

        "Product Category": "Unclassified",

        "Product Subcategory": "Unclassified",

        "Product Segment": "Unclassified",

        "Store Type": "Unspecified",

        "Sales Channel": "Unspecified",

        "Stock Status": "Unspecified"

    }

    for column, default in defaults.items():

        if column not in data.columns:

            data[column] = default

            notes.append(
                f"{column}: missing metadata "
                f"labeled '{default}'."
            )

        else:

            data[column] = clean_text(
                data[column]
            ).fillna(default)

    if "Product Description" not in data.columns:

        data["Product Description"] = (
            data["Product No"]
        )

        notes.append(
            "Product identifiers used as descriptions."
        )

    else:

        data["Product Description"] = (
            clean_text(
                data["Product Description"]
            ).fillna(data["Product No"])
        )

    # Derive financial totals from known values.

    data["Cost of Stocks"] = (

        data["Qty on hand"]

        *

        data["Stock Unit Cost Price"]

    )

    data["Stocks Selling Amount"] = (

        data["Qty on hand"]

        *

        data["Stock Unit Selling Price"]

    )

    notes.append(
        "Inventory cost and retail totals calculated "
        "from stock quantity and unit prices."
    )

    data["Start Date"] = (
        data["Start Date"]
        .dt.strftime("%Y-%m-%d")
    )

    data["End Date"] = (
        data["End Date"]
        .dt.strftime("%Y-%m-%d")
    )

    return (
        data[list(INVENTORY_COLUMNS)]
        .reset_index(drop=True),
        notes
    )


# ==================================================
# SALES STANDARDIZATION
# ==================================================

def standardize_sales(
    raw,
    mapping,
    inventory,
    dayfirst=False,
    positive_sales_only=False,
    remove_duplicates=False
):

    validate_mapping(
        mapping,
        SALES_ESSENTIAL
    )

    data = create_mapped_dataframe(
        raw,
        mapping
    )

    notes = []

    if remove_duplicates:

        before = len(data)

        data = data.drop_duplicates().copy()

        notes.append(
            f"Removed {before - len(data):,} "
            "identical sales rows."
        )

    data["Transaction Date"] = clean_dates(
        data["Transaction Date"],
        dayfirst
    )

    data["Qty Sold"] = clean_numeric(
        data["Qty Sold"]
    )

    for column in [
        "Product No",
        "Store"
    ]:

        data[column] = clean_text(
            data[column]
        )

    require_valid(
        data,
        SALES_ESSENTIAL,
        "Sales"
    )

    if "Is Return" in data.columns:

        data["Is Return"] = clean_return_flags(
            data["Is Return"]
        )

        require_valid(
            data,
            ["Is Return"],
            "Sales"
        )

    elif positive_sales_only:

        if (data["Qty Sold"] < 0).any():

            raise ValueError(
                "Negative sales quantities were found. "
                "Provide an explicit return indicator."
            )

        data["Is Return"] = 0

        notes.append(
            "All sales rows treated as non-return "
            "transactions by user confirmation."
        )

    else:

        raise ValueError(
            "Map a return indicator or confirm that "
            "the sales file contains only non-return sales."
        )

    inconsistent = (

        (data["Qty Sold"] < 0)

        &

        (data["Is Return"] == 0)

    )

    if inconsistent.any():

        raise ValueError(
            "Negative quantities were found in "
            "non-return transactions."
        )

    data["Is Return"] = (
        data["Is Return"].astype(int)
    )

    metadata = [
        "Product Description",
        "Supplier",
        "Product Division",
        "Product Category",
        "Product Subcategory",
        "Product Segment",
        "Sales Channel"
    ]

    lookup = (
        inventory.sort_values("Start Date")
        .drop_duplicates(
            ["Product No", "Store"],
            keep="last"
        )
        .set_index(
            ["Product No", "Store"]
        )
    )

    sales_keys = pd.MultiIndex.from_frame(
        data[["Product No", "Store"]]
    )

    for column in metadata:

        # Optional columns may be absent from the inventory file.
        matched = pd.Series(
            lookup[column].reindex(sales_keys).to_numpy()
            if column in lookup.columns else None,
            index=data.index,
            dtype="object"
        )

        if column == "Product Description":

            fallback = data["Product No"]

        else:

            fallback = "Unclassified"

        if column not in data.columns:

            data[column] = (
                matched.fillna(fallback)
            )

            notes.append(
                f"{column}: populated from matching "
                "inventory metadata where available."
            )

        else:

            data[column] = (
                clean_text(data[column])
                .fillna(matched)
                .fillna(fallback)
            )

    # Historical revenue and COGS must not be
    # estimated using current inventory prices.

    for column in [
        "Sales Amount",
        "Cogs"
    ]:

        if column not in data.columns:

            raise ValueError(
                f"Sales field '{column}' is required. "
                "Historical financial values cannot "
                "be inferred reliably from current prices."
            )

        data[column] = clean_numeric(
            data[column]
        )

    require_valid(
        data,
        ["Sales Amount", "Cogs"],
        "Sales"
    )

    if "Sales Type" not in data.columns:

        data["Sales Type"] = "Unspecified"

    if "Reason of Return" not in data.columns:

        data["Reason of Return"] = "Unspecified"

    if "Number of Transactions" not in data.columns:

        data["Number of Transactions"] = 1

        notes.append(
            "Transaction count set to one per sales row. "
            "This is a row-count convention, not a "
            "verified count of unique customer orders."
        )

    else:

        data["Number of Transactions"] = clean_numeric(
            data["Number of Transactions"]
        )

        require_valid(
            data,
            ["Number of Transactions"],
            "Sales"
        )

        if (
            data["Number of Transactions"] < 0
        ).any():

            raise ValueError(
                "Transaction counts cannot be negative."
            )

    data["Transaction Date"] = (
        data["Transaction Date"]
        .dt.strftime("%Y-%m-%d")
    )

    return (
        data[list(SALES_COLUMNS)]
        .reset_index(drop=True),
        notes
    )


# ==================================================
# CROSS-DATASET VALIDATION
# ==================================================

def validate_dataset_pair(
    sales,
    inventory
):

    if sales.empty or inventory.empty:

        raise ValueError(
            "Both datasets must contain records."
        )

    sales_dates = pd.to_datetime(
        sales["Transaction Date"]
    )

    analysis_date = sales_dates.max()

    history_days = int(
        (
            analysis_date
            - sales_dates.min()
        ).days
    ) + 1

    inventory_start = pd.to_datetime(
        inventory["Start Date"]
    )

    inventory_end = pd.to_datetime(
        inventory["End Date"]
    )

    active_inventory = inventory[

        (inventory_start <= analysis_date)

        &

        (inventory_end >= analysis_date)

    ].copy()

    if active_inventory.empty:

        raise ValueError(
            "No inventory records are valid on "
            f"the analysis date {analysis_date.date()}."
        )

    duplicate_keys = int(
        active_inventory.duplicated(
            ["Product No", "Store"],
            keep=False
        ).sum()
    )

    if duplicate_keys:

        raise ValueError(
            f"{duplicate_keys:,} active inventory rows "
            "share the same product-store key. "
            "Resolve overlapping records before analysis."
        )

    sales_keys = set(
        sales[
            ["Product No", "Store"]
        ].itertuples(
            index=False,
            name=None
        )
    )

    inventory_keys = set(
        active_inventory[
            ["Product No", "Store"]
        ].itertuples(
            index=False,
            name=None
        )
    )

    matched = len(
        sales_keys & inventory_keys
    )

    match_rate = (

        matched / len(inventory_keys) * 100

        if inventory_keys else 0

    )

    warnings = []

    if history_days < 90:

        raise ValueError(
            f"Only {history_days} calendar days "
            "of sales history were found. "
            "At least 90 days are required."
        )

    if matched == 0:

        raise ValueError(
            "No active inventory product-store "
            "identifiers match the sales dataset."
        )

    if match_rate < 50:

        warnings.append(
            "Fewer than half of active inventory keys "
            "appear in sales history. This may indicate "
            "genuine inactivity or inconsistent identifiers."
        )

    if active_inventory[
        "Qty on hand"
    ].sum() <= 0:

        raise ValueError(
            "No positive stock is available "
            "for inventory analysis."
        )

    return {

        "sales_records": len(sales),

        "inventory_records": len(inventory),

        "active_inventory_records": len(
            active_inventory
        ),

        "sales_history_days": history_days,

        "analysis_date": str(
            analysis_date.date()
        ),

        "matched_product_store_keys": matched,

        "inventory_match_percentage": round(
            match_rate, 2
        ),

        "warnings": warnings

    }


# ==================================================
# COMPLETE STANDARDIZATION PIPELINE
# ==================================================

def prepare_universal_datasets(
    sales_raw,
    inventory_raw,
    sales_mapping,
    inventory_mapping,
    dayfirst=False,
    positive_sales_only=False,
    allow_open_ended=False,
    remove_sales_duplicates=False,
    remove_inventory_duplicates=False
):

    inventory, inventory_notes = (
        standardize_inventory(

            raw=inventory_raw,

            mapping=inventory_mapping,

            dayfirst=dayfirst,

            allow_open_ended=allow_open_ended,

            remove_duplicates=(
                remove_inventory_duplicates
            )

        )
    )

    sales, sales_notes = standardize_sales(

        raw=sales_raw,

        mapping=sales_mapping,

        inventory=inventory,

        dayfirst=dayfirst,

        positive_sales_only=positive_sales_only,

        remove_duplicates=remove_sales_duplicates

    )

    validation = validate_dataset_pair(
        sales,
        inventory
    )

    return {

        "sales": sales,

        "inventory": inventory,

        "validation": validation,

        "standardization_notes": (
            inventory_notes + sales_notes
        )

    }
