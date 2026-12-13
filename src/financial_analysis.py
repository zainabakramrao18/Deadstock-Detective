
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"


def calculate_financial_summary(df):

    total_value = float(df["capital_tied_up"].sum())
    capital_at_risk = float(df["capital_at_risk"].sum())

    dead_stock = df[
        df["risk_category"] == "Potential Dead Stock"
    ]

    high_risk = df[
        df["risk_category"].isin([
            "Potential Dead Stock", "At Risk"
        ])
    ]

    return {
        "total_inventory_value": total_value,
        "capital_at_risk": capital_at_risk,
        "risk_percentage": (
            capital_at_risk / total_value * 100
            if total_value > 0 else 0
        ),
        "total_products": df["product_id"].nunique(),
        "total_stores": df["store_id"].nunique(),
        "total_records": len(df),
        "total_units": df["stock_on_hand"].sum(),
        "dead_stock_records": len(dead_stock),
        "dead_stock_units": dead_stock["stock_on_hand"].sum(),
        "dead_stock_value": dead_stock["capital_tied_up"].sum(),
        "high_risk_records": len(high_risk),
        "potential_revenue": df["potential_revenue"].sum(),
        "average_risk_score": df["risk_score"].mean()
    }


def group_financial_analysis(df, group_column):

    summary = df.groupby(
        group_column, dropna=False
    ).agg(
        unique_products=("product_id", "nunique"),
        product_store_records=("product_id", "size"),
        total_units=("stock_on_hand", "sum"),
        inventory_value=("capital_tied_up", "sum"),
        capital_at_risk=("capital_at_risk", "sum"),
        average_risk_score=("risk_score", "mean"),
        recent_sales=("sales_30d", "sum")
    ).reset_index()

    summary["risk_percentage"] = (
        summary["capital_at_risk"]
        .div(summary["inventory_value"].replace(0, float("nan")))
        .mul(100)
        .fillna(0)
    )

    return summary.sort_values(
        "capital_at_risk", ascending=False
    )


def run_financial_analysis():

    df = pd.read_csv(
        DATA_DIR / "analyzed_inventory.csv",
        low_memory=False
    )

    summary = calculate_financial_summary(df)

    pd.DataFrame([summary]).to_csv(
        DATA_DIR / "financial_summary.csv",
        index=False
    )

    for column, filename in [
        ("store_id", "store_analysis.csv"),
        ("division", "division_analysis.csv"),
        ("category", "category_analysis.csv"),
        ("risk_category", "risk_financial_analysis.csv")
    ]:
        group_financial_analysis(df, column).to_csv(
            DATA_DIR / filename,
            index=False
        )

    print("=" * 50)
    print("FINANCIAL ANALYSIS COMPLETED")
    print("=" * 50)

    for key, value in summary.items():
        print(
            f"{key.replace('_', ' ').title()}: "
            f"{value:,.2f}"
        )

    print("\nTop 5 stores by capital at risk:")

    stores = group_financial_analysis(df, "store_id")

    print(stores.head(5).to_string(index=False))

    print("\nAll financial reports saved successfully.")

    return summary


if __name__ == "__main__":
    run_financial_analysis()
