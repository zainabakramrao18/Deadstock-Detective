
from pathlib import Path

import pandas as pd
import numpy as np
import joblib

from src.prediction import FEATURES

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data" / "processed"

MODEL_DIR = BASE_DIR / "models"


def refresh_predictions():

    print("Loading optimized inventory...")

    df = pd.read_csv(
        DATA_DIR / "recommended_inventory.csv",
        low_memory=False
    )

    print("Loading existing trained model...")

    model = joblib.load(
        MODEL_DIR / "deadstock_model.joblib"
    )

    features = df[FEATURES].replace(
        [np.inf, -np.inf],
        np.nan
    )

    print("Generating predictions...")

    df["ml_inactivity_probability"] = (
        model.predict_proba(features)[:, 1] * 100
    ).round(2)

    df["ml_prediction"] = model.predict(features)

    df.to_csv(
        DATA_DIR / "final_inventory.csv",
        index=False
    )

    print("\n" + "=" * 50)
    print("FINAL INVENTORY UPDATED")
    print("=" * 50)

    print(f"Inventory records: {len(df):,}")

    print(
        "Transfer opportunities:",
        (
            df["recommended_action"]
            == "Evaluate Store Transfer"
        ).sum()
    )

    print("Existing ML model reused successfully.")

    print("Final inventory saved successfully.")

    return df


if __name__ == "__main__":
    refresh_predictions()
