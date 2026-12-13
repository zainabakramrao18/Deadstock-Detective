
from pathlib import Path

import pandas as pd
import numpy as np
import joblib

from src.preprocessing import preprocess_data
from src.risk_engine import calculate_risk
from src.recommendations import generate_recommendations
from src.prediction import FEATURES

BASE_DIR = Path(__file__).resolve().parent.parent

SALES_COLUMNS = [
    "Transaction Date",
    "Product No",
    "Store",
    "Qty Sold",
    "Is Return"
]

INVENTORY_COLUMNS = [
    "Start Date",
    "End Date",
    "Product No",
    "Product Description",
    "Product Division",
    "Product Category",
    "Product Subcategory",
    "Supplier",
    "Store",
    "Qty on hand",
    "Stock Unit Cost Price",
    "Stock Unit Selling Price"
]


def read_uploaded_file(file):

    file.seek(0)

    if file.name.lower().endswith(".csv"):
        return pd.read_csv(file, low_memory=False)

    if file.name.lower().endswith(".xlsx"):
        return pd.read_excel(file)

    raise ValueError("Unsupported file format.")


def validate_data(sales, inventory):

    sales.columns = sales.columns.str.strip()
    inventory.columns = inventory.columns.str.strip()

    missing_sales = [
        col for col in SALES_COLUMNS
        if col not in sales.columns
    ]

    missing_inventory = [
        col for col in INVENTORY_COLUMNS
        if col not in inventory.columns
    ]

    errors = []

    if missing_sales:
        errors.append(
            "Missing sales columns: "
            + ", ".join(missing_sales)
        )

    if missing_inventory:
        errors.append(
            "Missing inventory columns: "
            + ", ".join(missing_inventory)
        )

    if sales.empty:
        errors.append("Sales file is empty.")

    if inventory.empty:
        errors.append("Inventory file is empty.")

    if errors:
        raise ValueError("\n".join(errors))

    dates = pd.to_datetime(
        sales["Transaction Date"],
        errors="coerce"
    ).dropna()

    if dates.empty:
        raise ValueError("No valid sales dates found.")

    if (dates.max() - dates.min()).days < 89:
        raise ValueError(
            "At least 90 calendar days of sales "
            "history are required for reliable "
            "historical feature calculation."
        )


def run_pipeline(sales, inventory):

    sales = sales.copy()
    inventory = inventory.copy()

    print("STEP 1: Validating datasets...")

    validate_data(sales, inventory)

    print("STEP 2: Preprocessing inventory...")

    processed = preprocess_data(
        sales=sales,
        inventory=inventory,
        save_output=False
    )

    if processed.empty:
        raise ValueError(
            "No valid positive-stock inventory found."
        )

    print("STEP 3: Calculating inventory risk...")

    analyzed = calculate_risk(processed)

    print("STEP 4: Generating recommendations...")

    recommended = generate_recommendations(
        analyzed
    )

    print("STEP 5: Generating ML predictions...")

    model_path = (
        BASE_DIR / "models"
        / "deadstock_model.joblib"
    )

    if not model_path.exists():
        raise FileNotFoundError(
            "Trained ML model not found."
        )

    model = joblib.load(model_path)

    features = recommended[FEATURES].replace(
        [np.inf, -np.inf],
        np.nan
    )

    recommended["ml_inactivity_probability"] = (
        model.predict_proba(features)[:, 1] * 100
    ).round(2)

    recommended["ml_prediction"] = (
        model.predict(features)
    )

    print("\n" + "=" * 50)
    print("INVENTORY INTELLIGENCE PIPELINE COMPLETED")
    print("=" * 50)

    print(f"Records analyzed: {len(recommended):,}")

    print(
        f"Inventory value: "
        f"{recommended['capital_tied_up'].sum():,.2f}"
    )

    print(
        f"Capital at risk: "
        f"{recommended['capital_at_risk'].sum():,.2f}"
    )

    print("ML predictions generated successfully.")
    print("Original demo files remain unchanged.")

    return recommended


def test_pipeline():

    raw_dir = BASE_DIR / "data" / "raw"

    sales = pd.read_csv(
        raw_dir / "retail_sales_ml_apl.csv",
        low_memory=False
    )

    inventory = pd.read_csv(
        raw_dir / "retail_inventory_ml_apl.csv",
        low_memory=False
    )

    result = run_pipeline(sales, inventory)

    print("\nSample results:")

    print(
        result[
            [
                "product_id",
                "store_id",
                "risk_category",
                "risk_score",
                "ml_inactivity_probability",
                "recommended_action"
            ]
        ].head(5).to_string(index=False)
    )

    return result


if __name__ == "__main__":
    test_pipeline()
