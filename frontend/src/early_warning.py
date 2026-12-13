
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"

SEVERITY_ORDER = {
    "Critical": 4,
    "High": 3,
    "Medium": 2,
    "Low": 1
}


def generate_alerts(
    df,
    ai_threshold=79,
    decline_threshold=50,
    coverage_threshold=90,
    stockout_days=7,
    capital_threshold=500
):

    data = df.copy().reset_index(drop=True)

    required = [
        "product_id",
        "product_name",
        "store_id",
        "stock_on_hand",
        "sales_30d",
        "sales_90d",
        "previous_30d_sales",
        "sales_velocity",
        "days_of_inventory",
        "days_since_last_sale",
        "capital_tied_up",
        "capital_at_risk",
        "risk_category",
        "risk_score",
        "demand_trend_percent",
        "ml_inactivity_probability",
        "recommended_action"
    ]

    missing = [
        col for col in required
        if col not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Missing warning columns: {missing}"
        )

    alerts = []

    base_columns = [
        "product_id",
        "product_name",
        "store_id",
        "stock_on_hand",
        "capital_tied_up",
        "capital_at_risk",
        "risk_score",
        "risk_category",
        "recommended_action"
    ]

    def add_alert(
        mask,
        alert_type,
        severity,
        explanation,
        action
    ):

        subset = data.loc[
            mask.fillna(False),
            base_columns
        ].copy()

        if subset.empty:
            return

        subset["alert_type"] = alert_type
        subset["severity"] = severity
        subset["alert_reason"] = explanation
        subset["suggested_action"] = action

        alerts.append(subset)

    # ==========================================
    # 1. RAPID DEMAND DECLINE
    # ==========================================

    add_alert(
        (
            data["demand_trend_percent"]
            <= -decline_threshold
        )
        &
        (data["previous_30d_sales"] >= 3),

        "Rapid Demand Decline",
        "High",

        "Recent sales have declined substantially "
        "compared with the preceding 30-day period.",

        "Investigate demand changes and review "
        "future replenishment."
    )

    # ==========================================
    # 2. AI PREDICTIVE WARNING
    # ==========================================

    add_alert(
        (
            data["ml_inactivity_probability"]
            >= ai_threshold
        )
        &
        (data["risk_category"] != "Needs Review"),

        "AI Inactivity Warning",
        "High",

        "The machine learning inactivity score "
        "exceeds the selected decision threshold.",

        "Review the product in AI Predictions "
        "before approving inventory actions."
    )

    # ==========================================
    # 3. EXCESS INVENTORY COVERAGE
    # ==========================================

    add_alert(
        (
            data["days_of_inventory"]
            >= coverage_threshold
        )
        &
        (data["sales_velocity"] > 0),

        "Excess Inventory Coverage",
        "High",

        "Available inventory exceeds the selected "
        "number of estimated demand days.",

        "Evaluate redistribution, promotional "
        "discounts and reduced replenishment."
    )

    # ==========================================
    # 4. POTENTIAL STOCKOUT
    # ==========================================

    add_alert(
        (
            data["days_of_inventory"]
            <= stockout_days
        )
        &
        (data["sales_velocity"] > 0),

        "Potential Stockout",
        "Critical",

        "Estimated inventory coverage is below "
        "the selected stockout warning threshold.",

        "Review replenishment requirements "
        "and available transfer opportunities."
    )

    # ==========================================
    # 5. PROLONGED SALES INACTIVITY
    # ==========================================

    add_alert(
        (
            (data["days_since_last_sale"] >= 90)
            |
            (data["sales_90d"] == 0)
        )
        &
        (data["risk_category"] != "Needs Review"),

        "Prolonged Sales Inactivity",
        "High",

        "The product has no recorded sales "
        "during the recent 90-day window.",

        "Investigate inventory history and "
        "evaluate suitable recovery options."
    )

    # ==========================================
    # 6. FINANCIAL EXPOSURE
    # ==========================================

    add_alert(
        data["capital_at_risk"] >= capital_threshold,

        "High Financial Exposure",
        "Critical",

        "Flagged inventory cost exceeds the "
        "selected financial exposure threshold.",

        "Prioritize management investigation "
        "and evaluate recovery strategies."
    )

    # ==========================================
    # 7. INVENTORY VERIFICATION
    # ==========================================

    add_alert(
        data["risk_category"] == "Needs Review",

        "Inventory Verification Required",
        "Medium",

        "Available inventory history is insufficient "
        "for a confident dead stock classification.",

        "Verify inventory records and product "
        "availability before taking action."
    )

    # ==========================================
    # COMBINE ALERTS
    # ==========================================

    output_columns = base_columns + [
        "alert_type",
        "severity",
        "alert_reason",
        "suggested_action",
        "severity_rank",
        "alert_id"
    ]

    if not alerts:

        return pd.DataFrame(
            columns=output_columns
        )

    result = pd.concat(
        alerts,
        ignore_index=True
    )

    result["severity_rank"] = (
        result["severity"]
        .map(SEVERITY_ORDER)
    )

    result["alert_id"] = (
        result["product_id"].astype(str)
        + "|"
        + result["store_id"].astype(str)
        + "|"
        + result["alert_type"]
    )

    result = result.drop_duplicates(
        subset=["alert_id"]
    )

    result = result.sort_values(
        [
            "severity_rank",
            "capital_at_risk",
            "risk_score"
        ],
        ascending=False
    ).reset_index(drop=True)

    return result


def calculate_warning_summary(alerts):

    affected = alerts.drop_duplicates(
        subset=["product_id", "store_id"]
    )

    critical = alerts[
        alerts["severity"] == "Critical"
    ]

    return {
        "total_alerts": len(alerts),

        "critical_alerts": len(critical),

        "high_alerts": int(
            (alerts["severity"] == "High").sum()
        ),

        "medium_alerts": int(
            (alerts["severity"] == "Medium").sum()
        ),

        "affected_records": len(affected),

        "affected_products": (
            affected["product_id"].nunique()
        ),

        "affected_stores": (
            affected["store_id"].nunique()
        ),

        "affected_inventory_value": (
            affected["capital_tied_up"].sum()
        ),

        "capital_at_risk": (
            affected["capital_at_risk"].sum()
        ),

        "stockout_alerts": int(
            (
                alerts["alert_type"]
                == "Potential Stockout"
            ).sum()
        )
    }


def run_early_warning():

    df = pd.read_csv(
        DATA_DIR / "final_inventory.csv",
        low_memory=False
    )

    alerts = generate_alerts(df)

    summary = calculate_warning_summary(
        alerts
    )

    alerts.to_csv(
        DATA_DIR / "inventory_alerts.csv",
        index=False
    )

    pd.DataFrame([summary]).to_csv(
        DATA_DIR / "warning_summary.csv",
        index=False
    )

    print("\n" + "=" * 50)
    print("EARLY WARNING INTELLIGENCE")
    print("=" * 50)

    for key, value in summary.items():

        print(
            f"{key.replace('_', ' ').title()}: "
            f"{value:,.2f}"
        )

    print("\nAlert Types:")

    print(
        alerts["alert_type"].value_counts()
    )

    print("\nSeverity Distribution:")

    print(
        alerts["severity"].value_counts()
    )

    print("\nEarly warning analysis completed.")
    print("Alert reports saved successfully.")

    return alerts


if __name__ == "__main__":

    run_early_warning()
