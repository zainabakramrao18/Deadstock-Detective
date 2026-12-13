from pathlib import Path
import json
import time
from sklearn.base import clone
from sklearn.model_selection import FixedThresholdClassifier
from sklearn.inspection import permutation_importance
import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import (
    RandomForestClassifier,
    HistGradientBoostingClassifier
)
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    balanced_accuracy_score,
    average_precision_score,
    precision_recall_curve
)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
DATA_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

KEYS = ["Product No", "Store"]

FEATURES = [
    "stock_on_hand",
    "unit_cost",
    "selling_price",
    "sales_30d",
    "sales_60d",
    "sales_90d",
    "days_since_last_sale",
    "sales_velocity",
    "days_of_inventory",
    "inventory_record_age_days",
    "previous_30d_sales",
    "margin_percent",
    "demand_trend_percent"
]


def load_raw_data():

    sales = pd.read_csv(
        RAW_DIR / "retail_sales_ml_apl.csv",
        low_memory=False
    )

    inventory = pd.read_csv(
        RAW_DIR / "retail_inventory_ml_apl.csv",
        low_memory=False
    )

    sales.columns = sales.columns.str.strip()
    inventory.columns = inventory.columns.str.strip()

    sales["Transaction Date"] = pd.to_datetime(
        sales["Transaction Date"], errors="coerce"
    )

    inventory["Start Date"] = pd.to_datetime(
        inventory["Start Date"], errors="coerce"
    )

    end = inventory["End Date"].astype(str)

    inventory["End Date"] = pd.to_datetime(
        end.where(
            ~end.str.startswith("9999"),
            "2262-04-11"
        ),
        errors="coerce"
    )

    sales["Qty Sold"] = pd.to_numeric(
        sales["Qty Sold"], errors="coerce"
    )

    sales = sales[
        (sales["Is Return"] == 0)
        & (sales["Qty Sold"] > 0)
    ].dropna(subset=KEYS + ["Transaction Date"])

    numeric_columns = [
        "Qty on hand",
        "Stock Unit Cost Price",
        "Stock Unit Selling Price"
    ]

    for col in numeric_columns:
        inventory[col] = pd.to_numeric(
            inventory[col], errors="coerce"
        )

    inventory = inventory.dropna(
        subset=KEYS + [
            "Start Date",
            "End Date"
        ] + numeric_columns
    )

    return sales, inventory


def create_snapshot(sales, inventory, cutoff):

    cutoff = pd.Timestamp(cutoff)

    snapshot = inventory[
        (inventory["Start Date"] <= cutoff)
        & (inventory["End Date"] >= cutoff)
    ].copy()

    # Exclude ambiguous overlapping records.
    snapshot = snapshot[
        ~snapshot.duplicated(KEYS, keep=False)
    ]

    snapshot = snapshot[
        (snapshot["Qty on hand"] > 0)
        & (snapshot["Stock Unit Cost Price"] >= 0)
        & (snapshot["Stock Unit Selling Price"] >= 0)
    ].copy()

    snapshot = snapshot.rename(columns={
        "Qty on hand": "stock_on_hand",
        "Stock Unit Cost Price": "unit_cost",
        "Stock Unit Selling Price": "selling_price"
    })

    past = sales[
        sales["Transaction Date"] <= cutoff
    ]

    for days in [30, 60, 90]:

        recent = past[
            past["Transaction Date"]
            > cutoff - pd.Timedelta(days=days)
        ]

        totals = (
            recent.groupby(KEYS)["Qty Sold"]
            .sum()
            .reset_index(name=f"sales_{days}d")
        )

        snapshot = snapshot.merge(
            totals, on=KEYS, how="left"
        )

        snapshot[f"sales_{days}d"] = (
            snapshot[f"sales_{days}d"].fillna(0)
        )

    last_sales = (
        past.groupby(KEYS)["Transaction Date"]
        .max()
        .reset_index(name="last_sale_date")
    )

    snapshot = snapshot.merge(
        last_sales, on=KEYS, how="left"
    )

    snapshot["days_since_last_sale"] = (
        cutoff - snapshot["last_sale_date"]
    ).dt.days

    snapshot["inventory_record_age_days"] = (
        cutoff - snapshot["Start Date"]
    ).dt.days

    snapshot["sales_velocity"] = (
        snapshot["sales_30d"] / 30
    )

    snapshot["days_of_inventory"] = (
        snapshot["stock_on_hand"]
        / snapshot["sales_velocity"].replace(
            0, np.nan
        )
    )

    snapshot["previous_30d_sales"] = (
        snapshot["sales_60d"]
        - snapshot["sales_30d"]
    )

    snapshot["margin_percent"] = (
        (
            snapshot["selling_price"]
            - snapshot["unit_cost"]
        )
        / snapshot["selling_price"].replace(
            0, np.nan
        )
    ) * 100

    snapshot["demand_trend_percent"] = (
        (
            snapshot["sales_30d"]
            - snapshot["previous_30d_sales"]
        )
        / snapshot["previous_30d_sales"].replace(
            0, np.nan
        )
    ) * 100

    # Future sales are used ONLY to create labels.
    future = sales[
        (sales["Transaction Date"] > cutoff)
        & (
            sales["Transaction Date"]
            <= cutoff + pd.Timedelta(days=30)
        )
    ]

    future_sales = (
        future.groupby(KEYS)["Qty Sold"]
        .sum()
        .reset_index(name="future_sales_30d")
    )

    snapshot = snapshot.merge(
        future_sales,
        on=KEYS,
        how="left"
    )

    snapshot["future_sales_30d"] = (
        snapshot["future_sales_30d"].fillna(0)
    )

    snapshot["target"] = (
        snapshot["future_sales_30d"] == 0
    ).astype(int)

    snapshot["snapshot_date"] = cutoff

    return snapshot[
        KEYS + FEATURES + [
            "snapshot_date",
            "target"
        ]
    ]


def prepare_training_data():

    sales, inventory = load_raw_data()

    first_date = sales["Transaction Date"].min()
    last_date = sales["Transaction Date"].max()

    print(f"Data starts: {first_date.date()}")
    print(f"Data ends: {last_date.date()}")

    # At least 90 days of historical observation.
    start = first_date + pd.Timedelta(days=90)

    # Leave 30 days for future outcome labels.
    end = last_date - pd.Timedelta(days=30)

    dates = pd.date_range(
        start=start,
        end=end,
        freq="30D"
    )

    snapshots = []

    for cutoff in dates:

        snapshot = create_snapshot(
            sales, inventory, cutoff
        )

        snapshots.append(snapshot)

        print(
            f"Snapshot {cutoff.date()}: "
            f"{len(snapshot):,} records"
        )

    if len(snapshots) < 4:
        raise ValueError(
            "Insufficient historical snapshots."
        )

    dataset = pd.concat(
        snapshots, ignore_index=True
    )

    dataset = dataset.replace(
        [np.inf, -np.inf], np.nan
    )

    dataset.to_csv(
        DATA_DIR / "ml_training_data.csv",
        index=False
    )

    return dataset


def evaluate_model(model, X, y, threshold=None, probabilities=None):
    if probabilities is None:
        probabilities = model.predict_proba(X)[:, 1]
    predictions = (model.predict(X) if threshold is None
                   else (probabilities >= threshold).astype(int))
    tn, fp, fn, tp = confusion_matrix(y, predictions, labels=[0, 1]).ravel()
    return {
        "accuracy": float(accuracy_score(y, predictions)),
        "precision": float(precision_score(y, predictions, zero_division=0)),
        "recall": float(recall_score(y, predictions, zero_division=0)),
        "f1_score": float(f1_score(y, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, probabilities)),
        "balanced_accuracy": float(balanced_accuracy_score(y, predictions)),
        "average_precision": float(average_precision_score(y, probabilities)),
        "specificity": float(tn / (tn + fp)),
        "false_positive_rate": float(fp / (tn + fp)),
        "false_positives": int(fp),
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]]
    }


def optimize_threshold(model, X, y):
    rows = []
    probabilities = model.predict_proba(X)[:, 1]
    for threshold in np.linspace(0.05, 0.95, 91):
        threshold = round(float(threshold), 2)
        metrics = evaluate_model(model, X, y, threshold, probabilities)
        rows.append({"threshold": threshold, **metrics})
    table = pd.DataFrame(rows)
    best = table.sort_values(
        ["balanced_accuracy", "specificity", "threshold"],
        ascending=False
    ).iloc[0]
    threshold = float(best["threshold"])
    modes = {
        "aggressive": max(0.01, round(threshold - 0.10, 2)),
        "balanced": threshold,
        "conservative": min(0.99, round(threshold + 0.10, 2))
    }
    return threshold, modes, table


def train_models():

    dataset = prepare_training_data()

    dates = sorted(
        dataset["snapshot_date"].unique()
    )

    validation_date = dates[-2]
    test_date = dates[-1]

    train = dataset[
        dataset["snapshot_date"] < validation_date
    ]

    validation = dataset[
        dataset["snapshot_date"] == validation_date
    ]

    test = dataset[
        dataset["snapshot_date"] == test_date
    ]

    X_train = train[FEATURES]
    y_train = train["target"]

    X_val = validation[FEATURES]
    y_val = validation["target"]

    X_test = test[FEATURES]
    y_test = test["target"]

    for labels in [y_train, y_val, y_test]:
        if labels.nunique() < 2:
            raise ValueError(
                "A data split contains only one class."
            )

    print("\nTraining records:", len(train))
    print("Validation records:", len(validation))
    print("Testing records:", len(test))

    print(
        "Training inactivity rate:",
        round(y_train.mean() * 100, 2),
        "%"
    )

    models = {

        "Majority Baseline": Pipeline([
            ("imputer", SimpleImputer(
                strategy="median"
            )),
            ("model", DummyClassifier(
                strategy="most_frequent"
            ))
        ]),

        "Logistic Regression": Pipeline([
            ("imputer", SimpleImputer(
                strategy="median",
                add_indicator=True
            )),
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(
                max_iter=1000,
                random_state=42
            ))
        ]),

        "Random Forest": Pipeline([
            ("imputer", SimpleImputer(
                strategy="median",
                add_indicator=True
            )),
            ("model", RandomForestClassifier(
                n_estimators=100,
                max_depth=12,
                min_samples_leaf=10,
                n_jobs=-1,
                random_state=42
            ))
        ]),

        "Gradient Boosting": Pipeline([
            ("imputer", SimpleImputer(
                strategy="median",
                add_indicator=True
            )),
            ("model", HistGradientBoostingClassifier(
                max_iter=100,
                max_depth=6,
                random_state=42
            ))
        ])
    }

    validation_results = {}
    trained_models = {}

    for name, model in models.items():

        print(f"\nTraining {name}...")

        start_time = time.time()

        model.fit(X_train, y_train)

        metrics = evaluate_model(
            model, X_val, y_val
        )

        metrics["training_seconds"] = round(
            time.time() - start_time, 2
        )

        validation_results[name] = metrics
        trained_models[name] = model

        print(
            f"Validation F1: "
            f"{metrics['f1_score']:.4f}"
        )

        print(
            f"Validation ROC-AUC: "
            f"{metrics['roc_auc']:.4f}"
        )

    # Select on validation data, not test data.
    candidates = [
        name for name in trained_models
        if name != "Majority Baseline"
    ]

    best_name = max(
        candidates,
        key=lambda name:
        validation_results[name]["roc_auc"]
    )

    best_model = trained_models[best_name]

    # Select operating threshold using validation data only.
    threshold, modes, sweep = optimize_threshold(best_model, X_val, y_val)
    sweep.to_csv(MODEL_DIR / "threshold_analysis.csv", index=False)
    validation_optimized = evaluate_model(best_model, X_val, y_val, threshold)
    default_test_metrics = evaluate_model(best_model, X_test, y_test, 0.5)

    # Model-agnostic global feature importance on validation data.
    sample = X_val.sample(n=min(4000, len(X_val)), random_state=42)
    importance = permutation_importance(
        best_model, sample, y_val.loc[sample.index],
        scoring="roc_auc", n_repeats=3, random_state=42, n_jobs=1
    )
    feature_importance = pd.DataFrame({
        "feature": FEATURES,
        "importance": importance.importances_mean,
        "std": importance.importances_std
    }).sort_values("importance", ascending=False)
    feature_importance.to_csv(MODEL_DIR / "feature_importance.csv", index=False)
    precision, recall, thresholds = precision_recall_curve(
        y_val, best_model.predict_proba(X_val)[:, 1]
    )
    pd.DataFrame({"precision": precision, "recall": recall,
                  "threshold": np.r_[thresholds, np.nan]}).to_csv(
        MODEL_DIR / "precision_recall.csv", index=False)

    # Persist the threshold inside a standard sklearn pipeline so existing
    # callers of model.predict() automatically use the optimized threshold.
    optimized = clone(best_model)
    optimized.set_params(model=FixedThresholdClassifier(
        estimator=clone(best_model.named_steps["model"]),
        threshold=threshold, response_method="predict_proba"
    ))
    optimized.fit(X_train, y_train)
    best_model = optimized
    test_metrics = evaluate_model(best_model, X_test, y_test)
    print(f"Selected validation threshold: {threshold:.2f}")
    print(f"Default test false positives: {default_test_metrics['false_positives']:,}")
    print(f"Optimized test false positives: {test_metrics['false_positives']:,}")

    baseline_metrics = evaluate_model(
        trained_models["Majority Baseline"],
        X_test,
        y_test
    )

    print("\n" + "=" * 50)
    print("MACHINE LEARNING RESULTS")
    print("=" * 50)

    print(f"Selected model: {best_name}")

    for key, value in test_metrics.items():

        if isinstance(value, float):
            print(f"{key}: {value:.4f}")
        else:
            print(f"{key}: {value}")

    print("\nBaseline test metrics:")
    print(baseline_metrics)

    joblib.dump(
        best_model,
        MODEL_DIR / "deadstock_model.joblib"
    )

    report = {
        "best_model": best_name,
        "features": FEATURES,
        "training_records": len(train),
        "validation_records": len(validation),
        "testing_records": len(test),
        "validation_date": str(validation_date),
        "test_date": str(test_date),
        "validation_results": validation_results,
        "test_metrics": test_metrics,
        "baseline_test_metrics": baseline_metrics,
        "decision_threshold": threshold,
        "threshold_modes": modes,
        "threshold_objective": "balanced_accuracy",
        "validation_optimized_metrics": validation_optimized,
        "default_test_metrics": default_test_metrics,
        "feature_importance": feature_importance.to_dict(orient="records")
    }

    with open(
        MODEL_DIR / "model_metrics.json",
        "w"
    ) as file:
        json.dump(report, file, indent=4)

    # Apply model to current inventory.
    current = pd.read_csv(
        DATA_DIR / "recommended_inventory.csv",
        low_memory=False
    )

    X_current = current[FEATURES].replace(
        [np.inf, -np.inf], np.nan
    )

    current["ml_inactivity_probability"] = (
        best_model.predict_proba(X_current)[:, 1]
        * 100
    ).round(2)

    current["ml_prediction"] = (
        best_model.predict(X_current)
    )

    for mode, cutoff in modes.items():
        current[f"ml_prediction_{mode}"] = (
            best_model.predict_proba(X_current)[:, 1] >= cutoff
        ).astype(int)

    current.to_csv(
        DATA_DIR / "final_inventory.csv",
        index=False
    )

    print("\nModel saved successfully.")
    print("Model evaluation saved successfully.")
    print("Final inventory predictions saved.")

    return report


if __name__ == "__main__":
    train_models()
