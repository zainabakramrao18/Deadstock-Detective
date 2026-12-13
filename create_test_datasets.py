
from pathlib import Path

import pandas as pd


OUTPUT_DIR = Path("data") / "sample_uploads"

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================
# ELECTRONICS INVENTORY
# ==========================================

inventory = pd.DataFrame([

    [
        "ELEC-001", "Wireless Mouse",
        "Branch-A", "Accessories",
        120, 15, 30
    ],

    [
        "ELEC-001", "Wireless Mouse",
        "Branch-B", "Accessories",
        3, 15, 30
    ],

    [
        "ELEC-002", "Bluetooth Headphones",
        "Branch-A", "Audio",
        80, 35, 70
    ],

    [
        "ELEC-002", "Bluetooth Headphones",
        "Branch-B", "Audio",
        5, 35, 70
    ],

    [
        "ELEC-003", "USB Keyboard",
        "Branch-A", "Accessories",
        45, 20, 40
    ],

    [
        "ELEC-003", "USB Keyboard",
        "Branch-B", "Accessories",
        20, 20, 40
    ],

    [
        "ELEC-004", "Portable Speaker",
        "Branch-A", "Audio",
        60, 45, 90
    ],

    [
        "ELEC-004", "Portable Speaker",
        "Branch-B", "Audio",
        8, 45, 90
    ],

    [
        "ELEC-005", "HDMI Cable",
        "Branch-A", "Accessories",
        200, 5, 12
    ],

    [
        "ELEC-005", "HDMI Cable",
        "Branch-B", "Accessories",
        15, 5, 12
    ]

], columns=[

    "SKU",

    "Item Name",

    "Branch",

    "Category",

    "Current Stock",

    "Purchase Price",

    "Retail Price"

])


inventory["Snapshot Date"] = "2026-01-01"

inventory["Department"] = "Electronics"

inventory["Vendor"] = "Demo Electronics Supplier"


# ==========================================
# ELECTRONICS SALES HISTORY
# ==========================================

sales_rows = []

dates = pd.date_range(

    "2026-01-01",

    "2026-04-30",

    freq="D"

)

for index, day in enumerate(dates):

    for _, product in inventory.iterrows():

        sku = product["SKU"]

        branch = product["Branch"]

        quantity = 0

        if sku == "ELEC-001":

            if branch == "Branch-A":

                quantity = 1 if index < 20 else 0

            else:

                quantity = 3 if index % 3 == 0 else 0

        elif sku == "ELEC-002":

            if branch == "Branch-A":

                quantity = 1 if index < 15 else 0

            else:

                quantity = 2 if index % 4 == 0 else 0

        elif sku == "ELEC-003":

            quantity = 1 if index % 7 == 0 else 0

        elif sku == "ELEC-004":

            if branch == "Branch-A":

                quantity = 1 if index < 10 else 0

            else:

                quantity = 2 if index % 5 == 0 else 0

        elif sku == "ELEC-005":

            if branch == "Branch-A":

                quantity = 1 if index % 15 == 0 else 0

            else:

                quantity = 4 if index % 2 == 0 else 0

        if quantity > 0:

            sales_rows.append({

                "Order Date": day.strftime(
                    "%Y-%m-%d"
                ),

                "SKU": sku,

                "Item Name": product["Item Name"],

                "Branch": branch,

                "Units Sold": quantity,

                "Revenue": (
                    quantity
                    * product["Retail Price"]
                ),

                "Cost of Goods Sold": (
                    quantity
                    * product["Purchase Price"]
                ),

                "Returned": "No"

            })


sales = pd.DataFrame(sales_rows)


# ==========================================
# SAVE SAMPLE DATASETS
# ==========================================

sales.to_csv(

    OUTPUT_DIR / "electronics_sales.csv",

    index=False

)

inventory.to_csv(

    OUTPUT_DIR / "electronics_inventory.csv",

    index=False

)

print("=" * 50)

print("SYNTHETIC ELECTRONICS DATASETS CREATED")

print("=" * 50)

print(f"Sales records: {len(sales):,}")

print(f"Inventory records: {len(inventory):,}")

print(f"Products: {inventory['SKU'].nunique()}")

print(f"Stores: {inventory['Branch'].nunique()}")

print(f"Stock units: {inventory['Current Stock'].sum()}")

print(

    "Inventory cost:",

    (

        inventory["Current Stock"]

        *

        inventory["Purchase Price"]

    ).sum()

)

print(f"Files saved in: {OUTPUT_DIR.resolve()}")
