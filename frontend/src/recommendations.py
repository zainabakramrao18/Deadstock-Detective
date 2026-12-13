
from pathlib import Path
import pandas as pd
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"

# ==================================================
# OPTIMIZATION SETTINGS
# ==================================================

TARGET_COVERAGE_DAYS = 30
SOURCE_RESERVE_DAYS = 30
MINIMUM_TARGET_SALES = 3

HIGH_RISK_CATEGORIES = [
    "Potential Dead Stock",
    "At Risk"
]


# ==================================================
# TRANSFER CAPACITY
# ==================================================

def calculate_transfer_capacity(df):

    capacity = {}

    for _, row in df.iterrows():

        key = (
            row["product_id"],
            row["store_id"]
        )

        estimated_demand = (
            row["sales_velocity"]
            * TARGET_COVERAGE_DAYS
        )

        available_capacity = max(
            0,
            estimated_demand
            - row["stock_on_hand"]
        )

        capacity[key] = int(
            np.floor(available_capacity + 1e-9)
        )

    return capacity


# ==================================================
# RECOMMENDATION ENGINE
# ==================================================

def generate_recommendations(df):

    df = df.copy()

    # Prevent ambiguous product-store records
    if df.duplicated(
        ["product_id", "store_id"]
    ).any():

        raise ValueError(
            "Duplicate product-store records found."
        )

    # Prioritize the most financially important risks
    df = df.sort_values(
        ["priority_index", "risk_score"],
        ascending=[False, False],
        kind="stable"
    ).reset_index(drop=True)

    product_groups = {
        product_id: group
        for product_id, group
        in df.groupby("product_id")
    }

    # Initial estimated receiving capacity
    initial_capacity = calculate_transfer_capacity(df)

    # Capacity decreases as transfers are allocated
    remaining_capacity = initial_capacity.copy()

    recommendations = []

    for _, row in df.iterrows():

        category = row["risk_category"]

        stock = float(row["stock_on_hand"])
        price = float(row["selling_price"])
        cost = float(row["unit_cost"])

        source_velocity = float(
            row["sales_velocity"]
        )

        action = "Continue Monitoring"

        reason = (
            "Maintain normal inventory monitoring."
        )

        discount = 0
        target_store = ""
        transfer_units = 0

        target_sales_30d = 0
        target_stock = 0
        target_capacity_before = 0
        target_capacity_after = 0

        transfer_inventory_value = 0

        # Preserve estimated demand at source store
        source_reserve = min(
            stock,
            int(np.ceil(
                source_velocity * SOURCE_RESERVE_DAYS
            ))
        )

        transferable_stock = max(
            0,
            int(np.floor(stock - source_reserve))
        )

        break_even_discount = (
            max(
                0,
                (price - cost) / price * 100
            )
            if price > 0 else 0
        )

        # ==========================================
        # NEEDS REVIEW
        # ==========================================

        if category == "Needs Review":

            action = "Verify Inventory History"

            reason = (
                "Insufficient history. Confirm receipt "
                "dates and product availability."
            )

        # ==========================================
        # HIGH-RISK INVENTORY
        # ==========================================

        elif category in HIGH_RISK_CATEGORIES:

            eligible_targets = []

            if transferable_stock > 0:

                candidates = product_groups[
                    row["product_id"]
                ]

                for _, candidate in candidates.iterrows():

                    if (
                        candidate["store_id"]
                        == row["store_id"]
                    ):
                        continue

                    if (
                        candidate["sales_30d"]
                        < MINIMUM_TARGET_SALES
                    ):
                        continue

                    if (
                        candidate["sales_velocity"]
                        <= source_velocity
                    ):
                        continue

                    # Avoid transferring into another
                    # high-risk or uncertain record
                    if candidate["risk_category"] not in [
                        "Healthy", "Slow Moving"
                    ]:
                        continue

                    target_key = (
                        candidate["product_id"],
                        candidate["store_id"]
                    )

                    capacity = remaining_capacity.get(
                        target_key, 0
                    )

                    if capacity < 1:
                        continue

                    possible_units = min(
                        transferable_stock,
                        capacity
                    )

                    eligible_targets.append({
                        "store_id": candidate["store_id"],
                        "key": target_key,
                        "capacity": capacity,
                        "possible_units": possible_units,
                        "sales_30d": candidate["sales_30d"],
                        "sales_velocity": candidate[
                            "sales_velocity"
                        ],
                        "stock_on_hand": candidate[
                            "stock_on_hand"
                        ]
                    })

            # ======================================
            # SELECT BEST AVAILABLE DESTINATION
            # ======================================

            if eligible_targets:

                eligible_targets.sort(
                    key=lambda target: (
                        -target["possible_units"],
                        -target["sales_velocity"],
                        str(target["store_id"])
                    )
                )

                target = eligible_targets[0]

                target_store = target["store_id"]

                target_key = target["key"]

                transfer_units = int(
                    target["possible_units"]
                )

                target_capacity_before = (
                    remaining_capacity[target_key]
                )

                # Reserve capacity immediately
                remaining_capacity[target_key] -= (
                    transfer_units
                )

                target_capacity_after = (
                    remaining_capacity[target_key]
                )

                target_sales_30d = target["sales_30d"]

                target_stock = target["stock_on_hand"]

                transfer_inventory_value = (
                    transfer_units * cost
                )

                action = "Evaluate Store Transfer"

                reason = (
                    f"Transfer {transfer_units} units "
                    f"to store {target_store}. "
                    f"Destination recorded "
                    f"{target_sales_30d:.0f} sales "
                    f"in the last 30 days, compared "
                    f"with {row['sales_30d']:.0f} "
                    f"at the source store. "
                    f"Estimated destination capacity "
                    f"remaining after allocation: "
                    f"{target_capacity_after} units. "
                    f"Source retains "
                    f"{stock - transfer_units:.0f} units."
                )

            # ======================================
            # ALTERNATIVE RECOVERY STRATEGIES
            # ======================================

            elif (
                category == "Potential Dead Stock"
                and break_even_discount >= 10
            ):

                action = "Evaluate Clearance Campaign"

                discount = round(
                    min(
                        30,
                        break_even_discount * 0.8
                    ),
                    1
                )

                reason = (
                    "High inventory risk with no "
                    "suitable available transfer "
                    "allocation. Gross margin allows "
                    "evaluation of a clearance trial."
                )

            elif break_even_discount >= 10:

                action = "Test Promotional Discount"

                discount = round(
                    min(
                        15,
                        break_even_discount * 0.7
                    ),
                    1
                )

                reason = (
                    "Weak demand and no suitable "
                    "transfer allocation. Evaluate "
                    "a margin-conscious promotion."
                )

            else:

                action = "Explore Alternative Recovery"

                reason = (
                    "Limited discount margin and "
                    "no suitable transfer allocation. "
                    "Evaluate bundling, supplier "
                    "returns or alternative channels."
                )

        # ==========================================
        # SLOW-MOVING INVENTORY
        # ==========================================

        elif category == "Slow Moving":

            action = "Review Replenishment"

            reason = (
                "Review purchase quantities before "
                "ordering additional stock."
            )

        pause_replenishment = (
            category in HIGH_RISK_CATEGORIES
        )

        # ==========================================
        # SAVE RECOMMENDATION
        # ==========================================

        recommendations.append({

            # Existing application columns

            "recommended_action": action,

            "recommendation_reason": reason,

            "suggested_discount_percent": discount,

            "break_even_discount_percent": round(
                break_even_discount, 2
            ),

            "target_store": target_store,

            "suggested_transfer_units": transfer_units,

            "pause_replenishment": pause_replenishment,

            # New optimization columns

            "source_reserved_units": source_reserve,

            "source_transferable_units": transferable_stock,

            "source_stock_after_transfer": (
                stock - transfer_units
            ),

            "target_sales_30d": target_sales_30d,

            "target_stock_on_hand": target_stock,

            "target_capacity_before": target_capacity_before,

            "target_capacity_after": target_capacity_after,

            "transfer_inventory_value": round(
                transfer_inventory_value, 2
            )

        })

    recommendations_df = pd.DataFrame(
        recommendations
    )

    result = pd.concat(
        [df, recommendations_df],
        axis=1
    )

    # ==============================================
    # VALIDATE ALL TRANSFER ALLOCATIONS
    # ==============================================

    transfers = result[
        result["suggested_transfer_units"] > 0
    ]

    incoming = transfers.groupby(
        ["product_id", "target_store"]
    )["suggested_transfer_units"].sum()

    for key, allocated_units in incoming.items():

        allowed_capacity = initial_capacity.get(
            key, 0
        )

        if allocated_units > allowed_capacity:

            raise ValueError(
                f"Capacity exceeded for {key}: "
                f"{allocated_units} allocated, "
                f"{allowed_capacity} allowed."
            )

    if (
        transfers["suggested_transfer_units"]
        > transfers["source_transferable_units"]
    ).any():

        raise ValueError(
            "Source inventory reserve violated."
        )

    print(
        "Transfer validation passed: "
        "No destination capacity exceeded."
    )

    print(
        "Source validation passed: "
        "Estimated source reserves preserved."
    )

    return result.sort_values(
        "priority_index",
        ascending=False
    ).reset_index(drop=True)


# ==================================================
# TRANSFER SUMMARY
# ==================================================

def calculate_transfer_summary(df):

    transfers = df[
        df["recommended_action"]
        == "Evaluate Store Transfer"
    ]

    return {

        "transfer_opportunities": len(transfers),

        "total_transfer_units": int(
            transfers["suggested_transfer_units"].sum()
        ),

        "transfer_inventory_value": float(
            transfers["transfer_inventory_value"].sum()
        ),

        "source_stores": int(
            transfers["store_id"].nunique()
        ),

        "destination_stores": int(
            transfers["target_store"].nunique()
        ),

        "unique_transfer_products": int(
            transfers["product_id"].nunique()
        )

    }


# ==================================================
# EXECUTE RECOMMENDATION ENGINE
# ==================================================

def run_recommendations():

    df = pd.read_csv(
        DATA_DIR / "analyzed_inventory.csv",
        low_memory=False
    )

    result = generate_recommendations(df)

    result.to_csv(
        DATA_DIR / "recommended_inventory.csv",
        index=False
    )

    transfers = result[
        result["recommended_action"]
        == "Evaluate Store Transfer"
    ].copy()

    transfers.to_csv(
        DATA_DIR / "optimized_transfers.csv",
        index=False
    )

    summary = calculate_transfer_summary(result)

    pd.DataFrame([summary]).to_csv(
        DATA_DIR / "transfer_summary.csv",
        index=False
    )

    print("\n" + "=" * 60)
    print("OPTIMIZED RECOMMENDATION ENGINE COMPLETED")
    print("=" * 60)

    print("\nRecommended actions:")

    print(
        result["recommended_action"].value_counts()
    )

    print("\n" + "=" * 60)
    print("SMART TRANSFER OPTIMIZATION SUMMARY")
    print("=" * 60)

    print(
        f"Transfer opportunities: "
        f"{summary['transfer_opportunities']:,}"
    )

    print(
        f"Total transfer units: "
        f"{summary['total_transfer_units']:,}"
    )

    print(
        f"Inventory value eligible for redistribution: "
        f"{summary['transfer_inventory_value']:,.2f}"
    )

    print(
        f"Source stores: "
        f"{summary['source_stores']}"
    )

    print(
        f"Destination stores: "
        f"{summary['destination_stores']}"
    )

    print(
        f"Unique transfer products: "
        f"{summary['unique_transfer_products']}"
    )

    print("\nTop 10 optimized transfers:")

    columns = [
        "product_id",
        "store_id",
        "target_store",
        "suggested_transfer_units",
        "target_capacity_before",
        "target_capacity_after",
        "transfer_inventory_value"
    ]

    print(
        transfers[columns]
        .head(10)
        .to_string(index=False)
    )

    print("\nAll transfer allocations validated.")

    print("\nFiles saved:")

    print("recommended_inventory.csv")
    print("optimized_transfers.csv")
    print("transfer_summary.csv")

    return result


if __name__ == "__main__":
    run_recommendations()
