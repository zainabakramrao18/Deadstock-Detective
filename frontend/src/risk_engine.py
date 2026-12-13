
from pathlib import Path
import pandas as pd
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    BASE_DIR / "data" / "processed"
    / "processed_inventory.csv"
)

OUTPUT_FILE = (
    BASE_DIR / "data" / "processed"
    / "analyzed_inventory.csv"
)


def calculate_risk(df):

    df = df.copy()

    # 1. Sales inactivity score
    df["inactivity_score"] = (
        df["days_since_last_sale"]
        .fillna(90)
        .clip(0, 90) / 90
    ) * 100

    # 2. Excess inventory coverage score
    df["coverage_score"] = (
        df["days_of_inventory"]
        .fillna(180)
        .clip(0, 180) / 180
    ) * 100

    # 3. Demand decline score
    df["decline_score"] = (
        -df["demand_trend_percent"]
    ).fillna(0).clip(0, 100)

    # Sustained zero demand
    zero_demand = (
        (df["sales_30d"] == 0)
        & (df["previous_30d_sales"] == 0)
    )

    df.loc[zero_demand, "decline_score"] = 100

    # 4. Inventory record age score
    df["age_score"] = (
        df["inventory_record_age_days"]
        .fillna(0)
        .clip(0, 180) / 180
    ) * 100

    # Weighted risk score
    df["risk_score"] = (
        0.40 * df["inactivity_score"]
        + 0.30 * df["coverage_score"]
        + 0.20 * df["decline_score"]
        + 0.10 * df["age_score"]
    ).clip(0, 100).round(2)

    # Inventory classification
    conditions = [
        df["risk_score"] >= 75,
        df["risk_score"] >= 50,
        df["risk_score"] >= 25
    ]

    categories = [
        "Potential Dead Stock",
        "At Risk",
        "Slow Moving"
    ]

    df["risk_category"] = np.select(
        conditions,
        categories,
        default="Healthy"
    )

    # Recently recorded products with no sales
    # need observation rather than immediate clearance.
    insufficient_history = (
        (df["inventory_record_age_days"] < 30)
        & (df["sales_90d"] == 0)
    )

    df["requires_review"] = insufficient_history

    df.loc[
        insufficient_history,
        "risk_category"
    ] = "Needs Review"

    # Capital exposure
    high_risk = df["risk_category"].isin([
        "At Risk",
        "Potential Dead Stock"
    ])

    df["capital_at_risk"] = np.where(
        high_risk,
        df["capital_tied_up"],
        0
    )

    # Heuristic financial prioritization
    df["priority_index"] = (
        df["capital_tied_up"]
        * df["risk_score"] / 100
    ).round(2)

    df["risk_reason"] = df.apply(
        explain_risk, axis=1
    )

    return df.sort_values(
        "priority_index",
        ascending=False
    )


def explain_risk(row):

    reasons = []

    if pd.isna(row["last_sale_date"]):
        reasons.append(
            "No sale recorded in available history"
        )

    elif row["days_since_last_sale"] >= 60:
        reasons.append(
            f"No sales for "
            f"{int(row['days_since_last_sale'])} days"
        )

    if row["sales_30d"] == 0:
        reasons.append(
            "Zero sales in the last 30 days"
        )

    elif row["days_of_inventory"] >= 90:
        reasons.append(
            "Excess inventory relative to recent demand"
        )

    if (
        pd.notna(row["demand_trend_percent"])
        and row["demand_trend_percent"] <= -30
    ):
        reasons.append(
            "Recent demand declined by "
            f"{abs(row['demand_trend_percent']):.1f}%"
        )

    if row["inventory_record_age_days"] >= 90:
        reasons.append(
            "Long-running inventory record"
        )

    if row["requires_review"]:
        reasons.append(
            "Limited inventory record history; "
            "verify before taking action"
        )

    if not reasons:
        reasons.append(
            "No major risk indicators detected"
        )

    return " | ".join(reasons)


def run_risk_engine():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            "Processed inventory not found. "
            "Run python -m src.preprocessing first."
        )

    print("Loading processed inventory...")

    df = pd.read_csv(
        INPUT_FILE,
        low_memory=False
    )

    analyzed = calculate_risk(df)

    analyzed.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\n" + "=" * 50)
    print("DEADSTOCK RISK ANALYSIS COMPLETED")
    print("=" * 50)

    print(
        f"\nProduct-store records: {len(analyzed):,}"
    )

    print("\nInventory classification:")

    print(
        analyzed["risk_category"].value_counts()
    )

    print(
        f"\nTotal inventory value: "
        f"{analyzed['capital_tied_up'].sum():,.2f}"
    )

    print(
        f"Total capital at risk: "
        f"{analyzed['capital_at_risk'].sum():,.2f}"
    )

    print("\nTop 10 priority products:")

    columns = [
        "product_name",
        "store_id",
        "stock_on_hand",
        "risk_score",
        "risk_category",
        "capital_tied_up"
    ]

    print(
        analyzed[columns].head(10).to_string(
            index=False
        )
    )

    print(f"\nResults saved to: {OUTPUT_FILE}")

    return analyzed


if __name__ == "__main__":
    run_risk_engine()
    