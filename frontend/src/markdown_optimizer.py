
import numpy as np
import pandas as pd


OBJECTIVES = {
    "Maximize Gross Profit": "gross_profit",
    "Maximize Revenue": "revenue",
    "Maximize Capital Release": "capital_released",
    "Maximize Inventory Clearance": "units_sold"
}


def generate_discount_scenarios(
    df,
    maximum_discount=50,
    discount_step=5,
    demand_elasticity=2.0,
    minimum_margin=0,
    allow_below_cost=False,
    campaign_uplift=0
):

    if not 0 <= maximum_discount <= 95:
        raise ValueError("Invalid maximum discount.")

    if discount_step <= 0:
        raise ValueError("Discount step must be positive.")

    if demand_elasticity < 0:
        raise ValueError("Elasticity cannot be negative.")

    required_columns = [
        "product_id",
        "product_name",
        "store_id",
        "stock_on_hand",
        "unit_cost",
        "selling_price",
        "sales_30d",
        "sales_60d",
        "sales_90d",
        "risk_category",
        "capital_tied_up"
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns: {missing}"
        )

    data = df[required_columns].copy()

    numeric_columns = [
        "stock_on_hand",
        "unit_cost",
        "selling_price",
        "sales_30d",
        "sales_60d",
        "sales_90d"
    ]

    for col in numeric_columns:
        data[col] = pd.to_numeric(
            data[col],
            errors="coerce"
        )

    data = data.replace(
        [np.inf, -np.inf],
        np.nan
    ).dropna(
        subset=numeric_columns
    )

    data = data[
        (data["stock_on_hand"] > 0)
        & (data["selling_price"] > 0)
        & (data["unit_cost"] >= 0)
    ].copy()

    if data.empty:
        return pd.DataFrame()

    data["stock_on_hand"] = np.floor(
        data["stock_on_hand"]
    )

    data["baseline_demand"] = (
        0.50 * data["sales_30d"]
        + 0.30 * (data["sales_60d"] / 2)
        + 0.20 * (data["sales_90d"] / 3)
    ).clip(lower=0)

    discounts = sorted(
        set(
            list(
                range(
                    0,
                    maximum_discount + 1,
                    discount_step
                )
            )
            + [maximum_discount]
        )
    )

    scenarios = []

    for discount in discounts:

        scenario = data.copy()

        rate = discount / 100

        scenario["discount_percent"] = discount

        scenario["discounted_price"] = (
            scenario["selling_price"]
            * (1 - rate)
        )

        # Assumed price-response model.
        # Elasticity is user-defined, not learned.

        scenario["estimated_demand"] = (
            scenario["baseline_demand"]
            * (1 - rate) ** (-demand_elasticity)
        )

        # Optional additional campaign response.
        # This is an assumption, not a forecast.

        scenario["estimated_demand"] += (
            scenario["stock_on_hand"]
            * (campaign_uplift / 100)
            * rate
        )

        scenario["units_sold"] = np.floor(
            np.minimum(
                scenario["estimated_demand"],
                scenario["stock_on_hand"]
            )
        ).astype(int)

        scenario["revenue"] = (
            scenario["units_sold"]
            * scenario["discounted_price"]
        )

        scenario["cost_of_goods_sold"] = (
            scenario["units_sold"]
            * scenario["unit_cost"]
        )

        scenario["gross_profit"] = (
            scenario["revenue"]
            - scenario["cost_of_goods_sold"]
        )

        scenario["capital_released"] = (
            scenario["cost_of_goods_sold"]
        )

        scenario["remaining_stock"] = (
            scenario["stock_on_hand"]
            - scenario["units_sold"]
        )

        scenario["remaining_capital"] = (
            scenario["remaining_stock"]
            * scenario["unit_cost"]
        )

        scenario["clearance_percent"] = (
            scenario["units_sold"]
            / scenario["stock_on_hand"]
            * 100
        )

        scenario["gross_margin_percent"] = (
            (
                scenario["discounted_price"]
                - scenario["unit_cost"]
            )
            / scenario["discounted_price"]
            * 100
        )

        scenario["below_cost"] = (
            scenario["discounted_price"]
            < scenario["unit_cost"]
        )

        scenario["feasible"] = (
            scenario["gross_margin_percent"]
            >= minimum_margin
        )

        if not allow_below_cost:

            scenario["feasible"] &= (
                ~scenario["below_cost"]
            )

        scenarios.append(scenario)

    return pd.concat(
        scenarios,
        ignore_index=True
    )


def optimize_markdowns(
    df,
    objective="Maximize Gross Profit",
    maximum_discount=50,
    discount_step=5,
    demand_elasticity=2.0,
    minimum_margin=0,
    allow_below_cost=False,
    campaign_uplift=0
):

    if objective not in OBJECTIVES:
        raise ValueError("Invalid optimization objective.")

    scenarios = generate_discount_scenarios(
        df=df,
        maximum_discount=maximum_discount,
        discount_step=discount_step,
        demand_elasticity=demand_elasticity,
        minimum_margin=minimum_margin,
        allow_below_cost=allow_below_cost,
        campaign_uplift=campaign_uplift
    )

    if scenarios.empty:
        return pd.DataFrame(), scenarios

    keys = ["product_id", "store_id"]

    baseline = scenarios[
        scenarios["discount_percent"] == 0
    ][
        keys + [
            "units_sold",
            "revenue",
            "gross_profit",
            "capital_released"
        ]
    ].rename(columns={
        "units_sold": "baseline_units_sold",
        "revenue": "baseline_revenue",
        "gross_profit": "baseline_gross_profit",
        "capital_released": "baseline_capital_released"
    })

    feasible = scenarios[
        scenarios["feasible"]
    ].copy()

    if feasible.empty:
        return pd.DataFrame(), scenarios

    objective_column = OBJECTIVES[objective]

    # Prefer higher objective value.
    # Resolve ties using profit and lower discounts.

    sort_columns = list(dict.fromkeys([
        objective_column,
        "gross_profit",
        "discount_percent"
    ]))

    ascending = [
        col == "discount_percent"
        for col in sort_columns
    ]

    optimized = (
        feasible.sort_values(
            sort_columns,
            ascending=ascending
        )
        .drop_duplicates(
            subset=keys,
            keep="first"
        )
        .copy()
    )

    optimized = optimized.merge(
        baseline,
        on=keys,
        how="left",
        validate="one_to_one"
    )

    optimized["incremental_units"] = (
        optimized["units_sold"]
        - optimized["baseline_units_sold"]
    )

    optimized["incremental_revenue"] = (
        optimized["revenue"]
        - optimized["baseline_revenue"]
    )

    optimized["incremental_profit"] = (
        optimized["gross_profit"]
        - optimized["baseline_gross_profit"]
    )

    optimized["incremental_capital_release"] = (
        optimized["capital_released"]
        - optimized["baseline_capital_released"]
    )

    optimized["markdown_recommendation"] = np.select(
        [
            optimized["units_sold"] == 0,
            optimized["discount_percent"] == 0,
            optimized["below_cost"]
        ],
        [
            "Investigate Alternative Recovery",
            "Maintain Current Price",
            "Review Below-Cost Clearance"
        ],
        default="Evaluate Markdown Campaign"
    )

    optimized["optimization_objective"] = objective

    optimized = optimized.sort_values(
        "incremental_capital_release",
        ascending=False
    )

    return optimized, scenarios


def calculate_markdown_summary(optimized):

    if optimized.empty:
        return {}

    campaigns = optimized[
        optimized["discount_percent"] > 0
    ]

    return {
        "optimized_records": len(optimized),

        "markdown_candidates": len(campaigns),

        "average_discount": (
            float(campaigns["discount_percent"].mean())
            if not campaigns.empty else 0
        ),

        "estimated_units_sold": int(
            optimized["units_sold"].sum()
        ),

        "estimated_revenue": float(
            optimized["revenue"].sum()
        ),

        "estimated_gross_profit": float(
            optimized["gross_profit"].sum()
        ),

        "estimated_capital_release": float(
            optimized["capital_released"].sum()
        ),

        "remaining_capital": float(
            optimized["remaining_capital"].sum()
        ),

        "incremental_units": int(
            optimized["incremental_units"].sum()
        ),

        "incremental_revenue": float(
            optimized["incremental_revenue"].sum()
        ),

        "incremental_profit": float(
            optimized["incremental_profit"].sum()
        ),

        "incremental_capital_release": float(
            optimized["incremental_capital_release"].sum()
        ),

        "below_cost_records": int(
            optimized["below_cost"].sum()
        )
    }
