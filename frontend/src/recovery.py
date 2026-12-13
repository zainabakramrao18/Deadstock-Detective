
from pathlib import Path
import pandas as pd
import math

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"


def simulate_recovery(
    stock_on_hand,
    unit_cost,
    selling_price,
    discount_percent,
    sell_through_percent
):

    values = [
        stock_on_hand,
        unit_cost,
        selling_price,
        discount_percent,
        sell_through_percent
    ]

    if not all(math.isfinite(float(v)) for v in values):
        raise ValueError("All inputs must be finite.")

    if min(stock_on_hand, unit_cost, selling_price) < 0:
        raise ValueError("Inventory values cannot be negative.")

    if not 0 <= discount_percent <= 100:
        raise ValueError("Discount must be between 0 and 100.")

    if not 0 <= sell_through_percent <= 100:
        raise ValueError("Sell-through must be between 0 and 100.")

    discounted_price = selling_price * (
        1 - discount_percent / 100
    )

    units_sold = math.floor(
        stock_on_hand * sell_through_percent / 100
    )

    remaining_units = stock_on_hand - units_sold

    revenue = units_sold * discounted_price

    cost_of_goods_sold = units_sold * unit_cost

    gross_profit = revenue - cost_of_goods_sold

    capital_released = units_sold * unit_cost

    remaining_capital = remaining_units * unit_cost

    original_capital = stock_on_hand * unit_cost

    break_even_discount = (
        (1 - unit_cost / selling_price) * 100
        if selling_price > 0 else None
    )

    recovery_percentage = (
        revenue / original_capital * 100
        if original_capital > 0 else None
    )

    return {
        "original_stock": stock_on_hand,
        "original_selling_price": selling_price,
        "unit_cost": unit_cost,
        "discount_percent": discount_percent,
        "discounted_price": round(discounted_price, 2),
        "assumed_sell_through": sell_through_percent,
        "units_sold": units_sold,
        "remaining_units": remaining_units,
        "original_capital": round(original_capital, 2),
        "revenue": round(revenue, 2),
        "cost_of_goods_sold": round(cost_of_goods_sold, 2),
        "gross_profit": round(gross_profit, 2),
        "capital_released": round(capital_released, 2),
        "remaining_capital": round(remaining_capital, 2),
        "break_even_discount": (
            round(break_even_discount, 2)
            if break_even_discount is not None else None
        ),
        "cash_recovery_percentage": (
            round(recovery_percentage, 2)
            if recovery_percentage is not None else None
        ),
        "below_cost": discounted_price < unit_cost
    }


def compare_strategies(
    stock_on_hand,
    unit_cost,
    selling_price,
    sell_through_percent=70
):

    scenarios = []

    for discount in [0, 10, 20, 30, 40, 50]:

        result = simulate_recovery(
            stock_on_hand,
            unit_cost,
            selling_price,
            discount,
            sell_through_percent
        )

        scenarios.append(result)

    return pd.DataFrame(scenarios)


def run_recovery_demo():

    df = pd.read_csv(
        DATA_DIR / "final_inventory.csv",
        low_memory=False
    )

    product = df.sort_values(
        "priority_index",
        ascending=False
    ).iloc[0]

    print("=" * 50)
    print("FINANCIAL RECOVERY LAB")
    print("=" * 50)

    print("\nSelected product:", product["product_name"])
    print("Store:", product["store_id"])
    print("Available stock:", product["stock_on_hand"])
    print("Unit cost:", product["unit_cost"])
    print("Selling price:", product["selling_price"])

    scenarios = compare_strategies(
        product["stock_on_hand"],
        product["unit_cost"],
        product["selling_price"],
        sell_through_percent=70
    )

    columns = [
        "discount_percent",
        "discounted_price",
        "units_sold",
        "revenue",
        "gross_profit",
        "capital_released",
        "remaining_capital"
    ]

    print("\nDiscount scenario comparison:")
    print(scenarios[columns].to_string(index=False))

    scenarios.to_csv(
        DATA_DIR / "recovery_scenarios.csv",
        index=False
    )

    print("\nRecovery scenarios saved successfully.")

    return scenarios


if __name__ == "__main__":
    run_recovery_demo()
