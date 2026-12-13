
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"


STRATEGIES = {
    "AX": "Protect availability and monitor replenishment.",
    "AY": "Review demand frequently and maintain flexible stock.",
    "AZ": "Prioritize management review and limit excess exposure.",
    "BX": "Maintain routine inventory control.",
    "BY": "Use flexible replenishment and monitor demand.",
    "BZ": "Evaluate smaller orders and redistribution.",
    "CX": "Use simple inventory control procedures.",
    "CY": "Reduce excess stock and review order quantities.",
    "CZ": "Evaluate clearance, redistribution or assortment review."
}


def segment_inventory(df):

    required = [
        "product_id",
        "store_id",
        "stock_on_hand",
        "unit_cost",
        "selling_price",
        "sales_30d",
        "sales_60d",
        "sales_90d",
        "capital_tied_up",
        "capital_at_risk"
    ]

    missing = [
        col for col in required
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing segmentation columns: {missing}"
        )

    result = df.copy()

    numeric = [
        "stock_on_hand",
        "unit_cost",
        "selling_price",
        "sales_30d",
        "sales_60d",
        "sales_90d",
        "capital_tied_up",
        "capital_at_risk"
    ]

    for col in numeric:

        result[col] = pd.to_numeric(
            result[col], errors="coerce"
        )

        if (
            result[col].isna().any()
            or not np.isfinite(result[col]).all()
            or (result[col] < 0).any()
        ):
            raise ValueError(
                f"Invalid values in {col}"
            )

    if (
        (result["sales_60d"] < result["sales_30d"]).any()
        or
        (result["sales_90d"] < result["sales_60d"]).any()
    ):
        raise ValueError(
            "Historical sales windows are inconsistent."
        )

    # ==========================================
    # ABC FINANCIAL CLASSIFICATION
    # ==========================================

    # Historical sales valued at current selling price.
    # This is a proxy, not actual historical revenue.

    result["estimated_sales_value_90d"] = (
        result["sales_90d"]
        * result["selling_price"]
    )

    products = (
        result.groupby(
            "product_id",
            as_index=False
        )["estimated_sales_value_90d"]
        .sum()
        .sort_values(
            ["estimated_sales_value_90d", "product_id"],
            ascending=[False, True]
        )
    )

    total_value = (
        products["estimated_sales_value_90d"].sum()
    )

    if total_value > 0:

        products["sales_value_share"] = (
            products["estimated_sales_value_90d"]
            / total_value
        )

        products["cumulative_share"] = (
            products["sales_value_share"].cumsum()
        )

        previous_share = (
            products["cumulative_share"]
            - products["sales_value_share"]
        )

        products["abc_class"] = np.select(
            [
                products["estimated_sales_value_90d"] == 0,
                previous_share < 0.80,
                previous_share < 0.95
            ],
            ["C", "A", "B"],
            default="C"
        )

    else:

        products["sales_value_share"] = 0.0
        products["cumulative_share"] = 0.0
        products["abc_class"] = "C"

    result = result.merge(
        products[
            [
                "product_id",
                "abc_class",
                "sales_value_share"
            ]
        ],
        on="product_id",
        how="left",
        validate="many_to_one"
    )

    # ==========================================
    # XYZ DEMAND VARIABILITY
    # ==========================================

    result["period_1_sales"] = (
        result["sales_90d"]
        - result["sales_60d"]
    )

    result["period_2_sales"] = (
        result["sales_60d"]
        - result["sales_30d"]
    )

    result["period_3_sales"] = (
        result["sales_30d"]
    )

    periods = result[
        [
            "period_1_sales",
            "period_2_sales",
            "period_3_sales"
        ]
    ].astype(float)  # uploaded data can arrive as nullable/object types

    result["mean_monthly_demand"] = (
        periods.mean(axis=1)
    )

    result["demand_std"] = (
        periods.std(axis=1, ddof=0)
    )

    result["demand_variability"] = (
        result["demand_std"]
        / result["mean_monthly_demand"].replace(
            0, np.nan
        )
    )

    result["xyz_class"] = np.select(
        [
            result["mean_monthly_demand"] == 0,
            result["demand_variability"] <= 0.50,
            result["demand_variability"] <= 1.00
        ],
        ["Z", "X", "Y"],
        default="Z"
    )

    result["inventory_segment"] = (
        result["abc_class"]
        + result["xyz_class"]
    )

    result["segment_strategy"] = (
        result["inventory_segment"]
        .map(STRATEGIES)
    )

    result.loc[
        result["mean_monthly_demand"] == 0,
        "segment_strategy"
    ] = (
        "Investigate absence of recorded sales "
        "before making replenishment decisions."
    )

    return result


def calculate_segment_summary(df):

    summary = (
        df.groupby(
            "inventory_segment",
            as_index=False
        )
        .agg(
            records=("product_id", "size"),
            unique_products=("product_id", "nunique"),
            stock_units=("stock_on_hand", "sum"),
            inventory_value=("capital_tied_up", "sum"),
            capital_at_risk=("capital_at_risk", "sum"),
            estimated_sales_value=(
                "estimated_sales_value_90d", "sum"
            )
        )
    )

    summary["risk_percentage"] = np.where(
        summary["inventory_value"] > 0,
        summary["capital_at_risk"]
        / summary["inventory_value"] * 100,
        0
    )

    return summary


def run_segmentation():

    df = pd.read_csv(
        DATA_DIR / "final_inventory.csv",
        low_memory=False
    )

    segmented = segment_inventory(df)

    summary = calculate_segment_summary(
        segmented
    )

    segmented.to_csv(
        DATA_DIR / "segmented_inventory.csv",
        index=False
    )

    summary.to_csv(
        DATA_DIR / "segmentation_summary.csv",
        index=False
    )

    print("\n" + "=" * 50)
    print("ABC-XYZ INVENTORY SEGMENTATION")
    print("=" * 50)

    print(
        "\nTotal records:",
        f"{len(segmented):,}"
    )

    print("\nABC Classification:")

    print(
        segmented["abc_class"].value_counts()
    )

    print("\nXYZ Classification:")

    print(
        segmented["xyz_class"].value_counts()
    )

    print("\nCombined Segments:")

    print(
        segmented["inventory_segment"].value_counts()
    )

    print("\nFinancial Summary:")

    print(summary.to_string(index=False))

    print("\nSegmentation completed successfully.")

    return segmented


if __name__ == "__main__":

    run_segmentation()
