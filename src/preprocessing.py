
from pathlib import Path
import pandas as pd
import numpy as np

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

SALES_FILE = RAW_DIR / "retail_sales_ml_apl.csv"
INVENTORY_FILE = RAW_DIR / "retail_inventory_ml_apl.csv"

KEYS = ["Product No", "Store"]


def load_data():
    print("Loading real retail datasets...")

    sales = pd.read_csv(SALES_FILE, low_memory=False)
    inventory = pd.read_csv(INVENTORY_FILE, low_memory=False)

    sales.columns = sales.columns.str.strip()
    inventory.columns = inventory.columns.str.strip()

    print(f"Sales records: {len(sales):,}")
    print(f"Inventory records: {len(inventory):,}")

    return sales, inventory


def preprocess_data(
    sales=None,
    inventory=None,
    save_output=True
):

    # Support both local files and uploaded datasets
    if sales is None and inventory is None:

        sales, inventory = load_data()

    elif sales is None or inventory is None:

        raise ValueError(
            "Both sales and inventory datasets are required."
        )

    else:

        print("Processing uploaded retail datasets...")

        sales = sales.copy()
        inventory = inventory.copy()

        print(f"Sales records: {len(sales):,}")
        print(f"Inventory records: {len(inventory):,}")

    # Standardize column names
    sales.columns = sales.columns.str.strip()
    inventory.columns = inventory.columns.str.strip()

    # Convert dates
    sales["Transaction Date"] = pd.to_datetime(
        sales["Transaction Date"], errors="coerce"
    )

    inventory["Start Date"] = pd.to_datetime(
        inventory["Start Date"], errors="coerce"
    )

    # Handle open-ended inventory validity dates
    open_ended = (
        inventory["End Date"]
        .astype(str)
        .str.startswith("9999")
    )

    inventory["End Date"] = pd.to_datetime(
        inventory["End Date"].where(
            ~open_ended, "2262-04-11"
        ),
        errors="coerce"
    )

    # Use historical data cutoff, not today's date
    as_of = sales["Transaction Date"].max()

    if pd.isna(as_of):
        raise ValueError(
            "No valid transaction dates found."
        )

    print(f"Analysis date: {as_of.date()}")

    # Remove records without product or store identifiers
    sales = sales.dropna(
        subset=KEYS + ["Transaction Date"]
    ).copy()

    inventory = inventory.dropna(
        subset=KEYS + ["Start Date", "End Date"]
    ).copy()

    # Convert numerical columns
    inventory_numeric = [
        "Qty on hand",
        "Stock Unit Cost Price",
        "Stock Unit Selling Price"
    ]

    for col in inventory_numeric:

        inventory[col] = pd.to_numeric(
            inventory[col], errors="coerce"
        )

    sales["Qty Sold"] = pd.to_numeric(
        sales["Qty Sold"], errors="coerce"
    )

    sales["Is Return"] = pd.to_numeric(
        sales["Is Return"], errors="coerce"
    )

    # Reconstruct inventory at the analysis date
    snapshot = inventory[
        (inventory["Start Date"] <= as_of)
        & (inventory["End Date"] >= as_of)
    ].copy()

    # Detect ambiguous overlapping inventory records
    duplicates = snapshot.duplicated(
        KEYS, keep=False
    )

    if duplicates.any():

        raise ValueError(
            f"{duplicates.sum()} overlapping inventory rows found. "
            "Review inventory validity intervals before aggregation."
        )

    # Exclude invalid stock and financial values
    valid = (
        snapshot[inventory_numeric].notna().all(axis=1)
        & (snapshot[inventory_numeric] >= 0).all(axis=1)
        & np.isfinite(snapshot[inventory_numeric]).all(axis=1)
    )

    print(
        f"Invalid inventory rows excluded: "
        f"{(~valid).sum():,}"
    )

    snapshot = snapshot[valid].copy()

    # Analyze products that currently have stock
    snapshot = snapshot[
        snapshot["Qty on hand"] > 0
    ].copy()

    if snapshot.empty:

        raise ValueError(
            "No valid positive-stock inventory records "
            "found for the analysis date."
        )

    # Exclude returns from positive sales demand
    sales = sales[
        (sales["Is Return"] == 0)
        & (sales["Qty Sold"] > 0)
        & np.isfinite(sales["Qty Sold"])
        & (sales["Transaction Date"] <= as_of)
    ].copy()

    # Last recorded positive sale
    last_sales = (
        sales.groupby(KEYS)["Transaction Date"]
        .max()
        .reset_index(name="last_sale_date")
    )

    result = snapshot.merge(
        last_sales,
        on=KEYS,
        how="left",
        validate="one_to_one"
    )

    # Calculate sales across historical windows
    for days in [30, 60, 90]:

        recent = sales[
            sales["Transaction Date"]
            > as_of - pd.Timedelta(days=days)
        ]

        totals = (
            recent.groupby(KEYS)["Qty Sold"]
            .sum()
            .reset_index(name=f"sales_{days}d")
        )

        result = result.merge(
            totals,
            on=KEYS,
            how="left",
            validate="one_to_one"
        )

        result[f"sales_{days}d"] = (
            result[f"sales_{days}d"].fillna(0)
        )

    # Standardize column names
    result = result.rename(columns={
        "Product No": "product_id",
        "Product Description": "product_name",
        "Product Division": "division",
        "Product Category": "category",
        "Product Subcategory": "subcategory",
        "Store": "store_id",
        "Supplier": "supplier",
        "Qty on hand": "stock_on_hand",
        "Stock Unit Cost Price": "unit_cost",
        "Stock Unit Selling Price": "selling_price"
    })

    # Sales inactivity
    result["no_recorded_sale"] = (
        result["last_sale_date"].isna()
    )

    result["days_since_last_sale"] = (
        as_of - result["last_sale_date"]
    ).dt.days

    # Age of current inventory record, NOT physical stock age
    result["inventory_record_age_days"] = (
        as_of - result["Start Date"]
    ).dt.days

    # Daily sales velocity
    result["sales_velocity"] = (
        result["sales_30d"] / 30
    )

    # Estimated days of inventory coverage
    result["days_of_inventory"] = (
        result["stock_on_hand"]
        / result["sales_velocity"].replace(0, np.nan)
    )

    # Financial metrics
    result["capital_tied_up"] = (
        result["stock_on_hand"] * result["unit_cost"]
    )

    result["potential_revenue"] = (
        result["stock_on_hand"] * result["selling_price"]
    )

    result["unit_margin"] = (
        result["selling_price"] - result["unit_cost"]
    )

    result["margin_percent"] = (
        result["unit_margin"]
        / result["selling_price"].replace(0, np.nan)
    ) * 100

    # Compare recent demand with previous 30 days
    result["previous_30d_sales"] = (
        result["sales_60d"] - result["sales_30d"]
    )

    result["demand_trend_percent"] = (
        (
            result["sales_30d"]
            - result["previous_30d_sales"]
        )
        / result["previous_30d_sales"].replace(0, np.nan)
    ) * 100

    result["analysis_date"] = as_of.date()

    columns = [
        "product_id",
        "product_name",
        "division",
        "category",
        "subcategory",
        "store_id",
        "supplier",
        "stock_on_hand",
        "unit_cost",
        "selling_price",
        "last_sale_date",
        "no_recorded_sale",
        "days_since_last_sale",
        "inventory_record_age_days",
        "sales_30d",
        "sales_60d",
        "sales_90d",
        "previous_30d_sales",
        "sales_velocity",
        "days_of_inventory",
        "capital_tied_up",
        "potential_revenue",
        "unit_margin",
        "margin_percent",
        "demand_trend_percent",
        "analysis_date"
    ]

    result = result[columns]

    # Save only when requested
    # Uploaded datasets will remain in memory
    # instead of overwriting the original demo data

    if save_output:

        PROCESSED_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        output_file = (
            PROCESSED_DIR / "processed_inventory.csv"
        )

        result.to_csv(
            output_file,
            index=False
        )

    # Print preprocessing summary
    print("\n" + "=" * 50)
    print("PREPROCESSING COMPLETED")
    print("=" * 50)

    print(
        f"Product-store records: {len(result):,}"
    )

    print(
        f"Unique products: "
        f"{result['product_id'].nunique():,}"
    )

    print(
        f"Stores: {result['store_id'].nunique():,}"
    )

    print(
        f"Total stock: "
        f"{result['stock_on_hand'].sum():,.0f}"
    )

    print(
        f"Inventory value: "
        f"{result['capital_tied_up'].sum():,.2f}"
    )

    print(
        f"No recorded sale: "
        f"{result['no_recorded_sale'].sum():,}"
    )

    print("\nProduct divisions:")
    print(result["division"].value_counts())

    if save_output:

        print(f"\nSaved to: {output_file}")

    else:

        print(
            "\nUploaded data processed successfully."
        )

        print(
            "Original demo dataset remains unchanged."
        )

    return result


if __name__ == "__main__":
    preprocess_data()
