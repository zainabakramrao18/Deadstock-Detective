
from pathlib import Path
import json

import numpy as np
import pandas as pd


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "models"

DATA_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

FORECAST_WEIGHTS = {
    "recent": 0.50,
    "previous": 0.30,
    "oldest": 0.20
}

REQUIRED_COLUMNS = [
    "product_id",
    "product_name",
    "store_id",
    "stock_on_hand",
    "unit_cost",
    "sales_30d",
    "sales_60d",
    "sales_90d"
]


# ==================================================
# VALIDATION
# ==================================================

def validate_forecast_data(df):

    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing forecast columns: {missing}"
        )

    numeric_columns = [
        "stock_on_hand",
        "unit_cost",
        "sales_30d",
        "sales_60d",
        "sales_90d"
    ]

    for col in numeric_columns:

        values = pd.to_numeric(
            df[col],
            errors="coerce"
        )

        if (
            values.isna().any()
            or not np.isfinite(values).all()
            or (values < 0).any()
        ):
            raise ValueError(
                f"Invalid numeric values in {col}"
            )

    if (
        (df["sales_60d"] < df["sales_30d"]).any()
        or
        (df["sales_90d"] < df["sales_60d"]).any()
    ):
        raise ValueError(
            "Historical sales windows are inconsistent."
        )


# ==================================================
# DEMAND FORECASTING ENGINE
# ==================================================

def generate_demand_forecast(
    df,
    horizon=30,
    safety_stock_days=7
):

    if horizon not in [30, 60, 90]:
        raise ValueError(
            "Forecast horizon must be 30, 60 or 90 days."
        )

    if not 0 <= safety_stock_days <= 90:
        raise ValueError(
            "Safety stock days must be between 0 and 90."
        )

    result = df.copy()

    for col in [
        "stock_on_hand",
        "unit_cost",
        "sales_30d",
        "sales_60d",
        "sales_90d"
    ]:
        result[col] = pd.to_numeric(
            result[col],
            errors="coerce"
        )

    validate_forecast_data(result)

    # Separate cumulative sales into
    # three non-overlapping 30-day periods.

    result["demand_recent_30d"] = (
        result["sales_30d"]
    )

    result["demand_previous_30d"] = (
        result["sales_60d"]
        - result["sales_30d"]
    )

    result["demand_oldest_30d"] = (
        result["sales_90d"]
        - result["sales_60d"]
    )

    # Weighted moving-average forecast.

    result["forecast_30d"] = (
        result["demand_recent_30d"]
        * FORECAST_WEIGHTS["recent"]

        + result["demand_previous_30d"]
        * FORECAST_WEIGHTS["previous"]

        + result["demand_oldest_30d"]
        * FORECAST_WEIGHTS["oldest"]
    )

    result["baseline_forecast_30d"] = (
        result["sales_90d"] / 3
    )

    result["forecast_daily_demand"] = (
        result["forecast_30d"] / 30
    )

    result["forecast_60d"] = (
        result["forecast_30d"] * 2
    )

    result["forecast_90d"] = (
        result["forecast_30d"] * 3
    )

    result["forecast_horizon_days"] = horizon

    result["forecast_demand"] = (
        result["forecast_daily_demand"]
        * horizon
    )

    # ==============================================
    # FUTURE INVENTORY PROJECTIONS
    # ==============================================

    result["projected_remaining_stock"] = (
        result["stock_on_hand"]
        - result["forecast_demand"]
    ).clip(lower=0)

    result["projected_shortage_units"] = (
        result["forecast_demand"]
        - result["stock_on_hand"]
    ).clip(lower=0)

    result["projected_remaining_value"] = (
        result["projected_remaining_stock"]
        * result["unit_cost"]
    )

    result["estimated_depletion_days"] = (
        result["stock_on_hand"]
        / result["forecast_daily_demand"].replace(
            0, np.nan
        )
    )

    # Safety stock based on forecast daily demand.

    result["forecast_safety_stock"] = (
        result["forecast_daily_demand"]
        * safety_stock_days
    )

    result["forecast_target_stock"] = (
        result["forecast_demand"]
        + result["forecast_safety_stock"]
    )

    result["projected_excess_units"] = (
        result["stock_on_hand"]
        - result["forecast_target_stock"]
    ).clip(lower=0)

    result["projected_excess_value"] = (
        result["projected_excess_units"]
        * result["unit_cost"]
    )

    result["suggested_replenishment_units"] = (
        np.ceil(
            (
                result["forecast_target_stock"]
                - result["stock_on_hand"]
            ).clip(lower=0)
        )
    ).astype(int)

    # ==============================================
    # DEMAND TREND
    # ==============================================

    recent = result["demand_recent_30d"]
    previous = result["demand_previous_30d"]

    result["forecast_demand_trend"] = np.select(
        [
            (recent == 0) & (previous == 0),

            (recent > 0) & (previous == 0),

            recent > previous * 1.20,

            recent < previous * 0.80
        ],
        [
            "No Recent Demand",
            "Emerging Demand",
            "Increasing",
            "Declining"
        ],
        default="Stable"
    )

    # ==============================================
    # FUTURE INVENTORY CLASSIFICATION
    # ==============================================

    result["forecast_status"] = np.select(
        [
            result["forecast_30d"] == 0,

            result["projected_shortage_units"] > 0,

            (
                result["stock_on_hand"]
                < result["forecast_target_stock"]
            ),

            result["projected_excess_units"] > 0
        ],
        [
            "No Historical Demand",
            "Potential Stockout",
            "Below Safety Target",
            "Projected Excess"
        ],
        default="Balanced Inventory"
    )

    recommendations = {
        "No Historical Demand":
            "Investigate inactivity and review replenishment.",

        "Potential Stockout":
            "Review demand and replenishment requirements.",

        "Below Safety Target":
            "Review safety stock and supplier lead time.",

        "Projected Excess":
            "Evaluate redistribution or controlled promotions.",

        "Balanced Inventory":
            "Continue monitoring demand and inventory."
    }

    result["forecast_recommendation"] = (
        result["forecast_status"]
        .map(recommendations)
    )

    return result


# ==================================================
# FORECAST SUMMARY
# ==================================================

def apply_forecast_method(
    df,
    method,
    horizon,
    safety_days
):

    result = generate_demand_forecast(
        df,
        horizon=horizon,
        safety_stock_days=safety_days
    )

    if method == "Weighted Moving Average":

        return result

    if method == "Simple 90-Day Average":

        result["forecast_30d"] = (
            result["sales_90d"] / 3
        )

    elif method == "Last 30-Day Demand":

        result["forecast_30d"] = (
            result["sales_30d"]
        )

    result["forecast_daily_demand"] = (
        result["forecast_30d"] / 30
    )

    result["forecast_60d"] = (
        result["forecast_30d"] * 2
    )

    result["forecast_90d"] = (
        result["forecast_30d"] * 3
    )

    result["forecast_demand"] = (
        result["forecast_daily_demand"]
        * horizon
    )

    result["projected_remaining_stock"] = (
        result["stock_on_hand"]
        - result["forecast_demand"]
    ).clip(lower=0)

    result["projected_shortage_units"] = (
        result["forecast_demand"]
        - result["stock_on_hand"]
    ).clip(lower=0)

    result["projected_remaining_value"] = (
        result["projected_remaining_stock"]
        * result["unit_cost"]
    )

    result["estimated_depletion_days"] = (
        result["stock_on_hand"]
        / result["forecast_daily_demand"].replace(
            0, np.nan
        )
    )

    result["forecast_safety_stock"] = (
        result["forecast_daily_demand"]
        * safety_days
    )

    result["forecast_target_stock"] = (
        result["forecast_demand"]
        + result["forecast_safety_stock"]
    )

    result["projected_excess_units"] = (
        result["stock_on_hand"]
        - result["forecast_target_stock"]
    ).clip(lower=0)

    result["projected_excess_value"] = (
        result["projected_excess_units"]
        * result["unit_cost"]
    )

    result["suggested_replenishment_units"] = (
        np.ceil(
            (
                result["forecast_target_stock"]
                - result["stock_on_hand"]
            ).clip(lower=0)
        )
    ).astype(int)

    result["forecast_status"] = np.select(
        [
            result["sales_90d"] == 0,

            result["forecast_30d"] == 0,

            result["projected_shortage_units"] > 0,

            (
                result["stock_on_hand"]
                < result["forecast_target_stock"]
            ),

            result["projected_excess_units"] > 0
        ],
        [
            "No Historical Demand",
            "Zero Forecast Demand",
            "Potential Stockout",
            "Below Safety Target",
            "Projected Excess"
        ],
        default="Balanced Inventory"
    )

    recommendations = {
        "No Historical Demand":
            "Investigate inactivity before replenishing.",

        "Zero Forecast Demand":
            "Review older sales history and demand changes.",

        "Potential Stockout":
            "Review replenishment and supplier lead time.",

        "Below Safety Target":
            "Review safety stock requirements.",

        "Projected Excess":
            "Evaluate redistribution or promotions.",

        "Balanced Inventory":
            "Continue monitoring inventory."
    }

    result["forecast_recommendation"] = (
        result["forecast_status"]
        .map(recommendations)
    )

    return result


def calculate_forecast_summary(df):

    return {
        "total_records": int(len(df)),

        "forecast_demand": float(
            df["forecast_demand"].sum()
        ),

        "projected_remaining_stock": float(
            df["projected_remaining_stock"].sum()
        ),

        "projected_excess_units": float(
            df["projected_excess_units"].sum()
        ),

        "projected_excess_value": float(
            df["projected_excess_value"].sum()
        ),

        "projected_shortage_units": float(
            df["projected_shortage_units"].sum()
        ),

        "potential_stockout_records": int(
            (
                df["forecast_status"]
                == "Potential Stockout"
            ).sum()
        ),

        "no_demand_records": int(
            (
                df["forecast_status"]
                == "No Historical Demand"
            ).sum()
        ),

        "excess_inventory_records": int(
            (df["projected_excess_units"] > 0).sum()
        ),

        "suggested_replenishment_units": int(
            df["suggested_replenishment_units"].sum()
        )
    }


# ==================================================
# HISTORICAL FORECAST EVALUATION
# ==================================================

def evaluate_forecast(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = actual - predicted

    mae = np.mean(np.abs(errors))

    rmse = np.sqrt(
        np.mean(errors ** 2)
    )

    total_actual = np.sum(np.abs(actual))

    wape = (
        np.sum(np.abs(errors)) / total_actual
        if total_actual > 0
        else None
    )

    return {
        "mae": float(mae),
        "rmse": float(rmse),
        "wape": float(wape)
        if wape is not None
        else None,

        "mean_actual": float(
            np.mean(actual)
        ),

        "mean_forecast": float(
            np.mean(predicted)
        )
    }


def backtest_forecasting():

    from src.prediction import (
        load_raw_data,
        create_snapshot
    )

    sales, inventory = load_raw_data()

    first_date = sales["Transaction Date"].min()
    last_date = sales["Transaction Date"].max()

    dates = pd.date_range(
        start=first_date + pd.Timedelta(days=90),
        end=last_date - pd.Timedelta(days=30),
        freq="30D"
    )

    if len(dates) == 0:
        raise ValueError(
            "Insufficient history for forecast evaluation."
        )

    records = []

    for cutoff in dates:

        snapshot = create_snapshot(
            sales,
            inventory,
            cutoff
        )

        future = sales[
            (sales["Transaction Date"] > cutoff)
            &
            (
                sales["Transaction Date"]
                <= cutoff + pd.Timedelta(days=30)
            )
        ]

        actual = (
            future.groupby(
                ["Product No", "Store"]
            )["Qty Sold"]
            .sum()
            .reset_index(name="actual_demand")
        )

        snapshot = snapshot.merge(
            actual,
            on=["Product No", "Store"],
            how="left"
        )

        snapshot["actual_demand"] = (
            snapshot["actual_demand"].fillna(0)
        )

        snapshot["weighted_forecast"] = (
            snapshot["sales_30d"] * 0.50

            + (
                snapshot["sales_60d"]
                - snapshot["sales_30d"]
            ) * 0.30

            + (
                snapshot["sales_90d"]
                - snapshot["sales_60d"]
            ) * 0.20
        )

        snapshot["average_forecast"] = (
            snapshot["sales_90d"] / 3
        )

        snapshot["last_period_forecast"] = (
            snapshot["sales_30d"]
        )

        snapshot["snapshot_date"] = cutoff

        records.append(
            snapshot[
                [
                    "snapshot_date",
                    "actual_demand",
                    "weighted_forecast",
                    "average_forecast",
                    "last_period_forecast"
                ]
            ]
        )

        print(
            f"Backtest {cutoff.date()}: "
            f"{len(snapshot):,} records"
        )

    backtest = pd.concat(
        records,
        ignore_index=True
    )

    methods = {
        "Weighted Moving Average":
            "weighted_forecast",

        "Simple 90-Day Average":
            "average_forecast",

        "Last 30-Day Demand":
            "last_period_forecast"
    }

    results = {}

    for name, column in methods.items():

        results[name] = evaluate_forecast(
            backtest["actual_demand"],
            backtest[column]
        )

    report = {
        "forecast_method":
            "Weighted Moving Average",

        "forecast_weights":
            FORECAST_WEIGHTS,

        "backtest_records":
            int(len(backtest)),

        "backtest_snapshots":
            int(len(dates)),

        "forecast_horizon_days":
            30,

        "results":
            results
    }

    backtest.to_csv(
        DATA_DIR / "forecast_backtest.csv",
        index=False
    )

    with open(
        MODEL_DIR / "forecast_metrics.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4
        )

    return report


# ==================================================
# RUN FORECASTING MODULE
# ==================================================

def run_forecasting():

    print("Loading analyzed inventory...")

    df = pd.read_csv(
        DATA_DIR / "final_inventory.csv",
        low_memory=False
    )

    print("Generating demand forecasts...")

    forecast = generate_demand_forecast(
        df,
        horizon=30,
        safety_stock_days=7
    )

    summary = calculate_forecast_summary(
        forecast
    )

    forecast.to_csv(
        DATA_DIR / "forecast_inventory.csv",
        index=False
    )

    pd.DataFrame(
        [summary]
    ).to_csv(
        DATA_DIR / "forecast_summary.csv",
        index=False
    )

    print("\n" + "=" * 50)
    print("DEMAND FORECASTING RESULTS")
    print("=" * 50)

    for key, value in summary.items():

        print(
            f"{key.replace('_', ' ').title()}: "
            f"{value:,.2f}"
        )

    print("\nForecast Status Distribution:")

    print(
        forecast["forecast_status"]
        .value_counts()
    )

    print("\nRunning historical forecast backtest...")

    report = backtest_forecasting()

    print("\n" + "=" * 50)
    print("FORECAST MODEL EVALUATION")
    print("=" * 50)

    for name, values in report["results"].items():

        print(f"\n{name}")

        for key, value in values.items():

            if value is not None:

                print(f"{key}: {value:.4f}")

    print("\nForecast inventory saved successfully.")
    print("Forecast evaluation saved successfully.")

    return forecast


if __name__ == "__main__":

    run_forecasting()
