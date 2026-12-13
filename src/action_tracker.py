
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone, date
import sqlite3
import math

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_DIR = BASE_DIR / "data" / "database"
DATABASE_PATH = DATABASE_DIR / "action_tracker.db"

STATUSES = [
    "Pending",
    "Approved",
    "In Progress",
    "Completed",
    "Rejected"
]

PRIORITIES = [
    "Low",
    "Medium",
    "High",
    "Critical"
]

TRANSITIONS = {
    "Pending": ["Pending", "Approved", "Rejected"],
    "Approved": ["Approved", "In Progress", "Rejected"],
    "In Progress": ["In Progress", "Completed", "Rejected"],
    "Completed": ["Completed"],
    "Rejected": ["Rejected"]
}


def current_timestamp():

    return datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    )


@contextmanager
def get_connection():

    DATABASE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=15
    )

    connection.row_factory = sqlite3.Row

    try:

        connection.execute(
            "PRAGMA foreign_keys = ON"
        )

        yield connection

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS actions (

                action_id INTEGER PRIMARY KEY AUTOINCREMENT,

                dataset_id TEXT NOT NULL,

                analysis_date TEXT NOT NULL,

                product_id TEXT NOT NULL,

                product_name TEXT NOT NULL,

                store_id TEXT NOT NULL,

                risk_category TEXT,

                risk_score REAL DEFAULT 0,

                recommended_action TEXT NOT NULL,

                target_store TEXT,

                suggested_units REAL DEFAULT 0,

                inventory_value REAL DEFAULT 0,

                assigned_to TEXT NOT NULL,

                priority TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'Pending',

                deadline TEXT NOT NULL,

                notes TEXT,

                actual_units_sold INTEGER DEFAULT 0,

                actual_revenue REAL DEFAULT 0,

                actual_capital_released REAL DEFAULT 0,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL,

                completed_at TEXT,

                UNIQUE (
                    dataset_id,
                    analysis_date,
                    product_id,
                    store_id,
                    recommended_action
                )

            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS action_history (

                history_id INTEGER PRIMARY KEY AUTOINCREMENT,

                action_id INTEGER NOT NULL,

                old_status TEXT,

                new_status TEXT NOT NULL,

                notes TEXT,

                changed_at TEXT NOT NULL,

                FOREIGN KEY(action_id)
                    REFERENCES actions(action_id)

            )
        """)


def safe_number(value):

    try:

        number = float(value)

        if math.isfinite(number):
            return number

    except (ValueError, TypeError):

        pass

    return 0.0


def safe_text(value):

    if pd.isna(value):
        return ""

    return str(value)


def create_action(
    product,
    dataset_id,
    assigned_to,
    priority,
    deadline,
    notes=""
):

    initialize_database()

    assigned_to = assigned_to.strip()

    if not assigned_to:

        raise ValueError(
            "Enter the responsible person's name."
        )

    if priority not in PRIORITIES:

        raise ValueError("Invalid priority.")

    deadline = date.fromisoformat(
        str(deadline)
    ).isoformat()

    timestamp = current_timestamp()

    try:

        with get_connection() as connection:

            cursor = connection.execute("""
                INSERT INTO actions (

                    dataset_id,
                    analysis_date,
                    product_id,
                    product_name,
                    store_id,
                    risk_category,
                    risk_score,
                    recommended_action,
                    target_store,
                    suggested_units,
                    inventory_value,
                    assigned_to,
                    priority,
                    status,
                    deadline,
                    notes,
                    created_at,
                    updated_at

                )

                VALUES (
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?
                )
            """, (

                dataset_id,

                safe_text(
                    product.get("analysis_date", "")
                ),

                safe_text(product["product_id"]),

                safe_text(product["product_name"]),

                safe_text(product["store_id"]),

                safe_text(
                    product.get("risk_category", "")
                ),

                safe_number(
                    product.get("risk_score", 0)
                ),

                safe_text(
                    product["recommended_action"]
                ),

                safe_text(
                    product.get("target_store", "")
                ),

                safe_number(
                    product.get(
                        "suggested_transfer_units",
                        0
                    )
                ),

                safe_number(
                    product.get("capital_tied_up", 0)
                ),

                assigned_to,

                priority,

                "Pending",

                deadline,

                notes,

                timestamp,

                timestamp

            ))

            action_id = cursor.lastrowid

            connection.execute("""
                INSERT INTO action_history (

                    action_id,
                    old_status,
                    new_status,
                    notes,
                    changed_at

                )

                VALUES (?, ?, ?, ?, ?)
            """, (

                action_id,
                None,
                "Pending",
                "Action created.",
                timestamp

            ))

        return action_id

    except sqlite3.IntegrityError as error:

        raise ValueError(
            "An action already exists for this "
            "product, store, recommendation "
            "and analysis date."
        ) from error


def get_actions(dataset_id):

    initialize_database()

    with get_connection() as connection:

        df = pd.read_sql_query("""
            SELECT *
            FROM actions
            WHERE dataset_id = ?
            ORDER BY action_id DESC
        """, connection, params=(dataset_id,))

    if not df.empty:

        df["is_overdue"] = (

            (
                pd.to_datetime(
                    df["deadline"]
                ).dt.date < date.today()
            )

            &

            (
                ~df["status"].isin([
                    "Completed",
                    "Rejected"
                ])
            )

        )

    else:

        df["is_overdue"] = pd.Series(
            dtype=bool
        )

    return df


def update_action(
    action_id,
    dataset_id,
    status,
    assigned_to,
    priority,
    deadline,
    notes,
    actual_units_sold=0,
    actual_revenue=0,
    actual_capital_released=0
):

    if status not in STATUSES:

        raise ValueError("Invalid status.")

    if priority not in PRIORITIES:

        raise ValueError("Invalid priority.")

    if not assigned_to.strip():

        raise ValueError("Assignee is required.")

    deadline = date.fromisoformat(
        str(deadline)
    ).isoformat()

    financial_values = [
        actual_units_sold,
        actual_revenue,
        actual_capital_released
    ]

    if any(
        not math.isfinite(float(value))
        or float(value) < 0
        for value in financial_values
    ):

        raise ValueError(
            "Actual results must be finite "
            "and non-negative."
        )

    if float(actual_units_sold) % 1 != 0:

        raise ValueError(
            "Units sold must be a whole number."
        )

    timestamp = current_timestamp()

    with get_connection() as connection:

        existing = connection.execute("""
            SELECT *
            FROM actions
            WHERE action_id = ?
            AND dataset_id = ?
        """, (
            action_id,
            dataset_id
        )).fetchone()

        if existing is None:

            raise ValueError("Action not found.")

        old_status = existing["status"]

        if status not in TRANSITIONS[old_status]:

            raise ValueError(
                f"Cannot change {old_status} "
                f"directly to {status}."
            )

        if status != "Completed":

            actual_units_sold = 0
            actual_revenue = 0
            actual_capital_released = 0

        if (
            actual_capital_released
            > existing["inventory_value"] + 0.01
        ):

            raise ValueError(
                "Reported inventory cost released "
                "cannot exceed the original "
                "inventory value for this action."
            )

        completed_at = existing["completed_at"]

        if (
            status == "Completed"
            and completed_at is None
        ):

            completed_at = timestamp

        connection.execute("""
            UPDATE actions

            SET status = ?,

                assigned_to = ?,

                priority = ?,

                deadline = ?,

                notes = ?,

                actual_units_sold = ?,

                actual_revenue = ?,

                actual_capital_released = ?,

                updated_at = ?,

                completed_at = ?

            WHERE action_id = ?
            AND dataset_id = ?
        """, (

            status,

            assigned_to.strip(),

            priority,

            deadline,

            notes,

            int(actual_units_sold),

            float(actual_revenue),

            float(actual_capital_released),

            timestamp,

            completed_at,

            action_id,

            dataset_id

        ))

        connection.execute("""
            INSERT INTO action_history (

                action_id,
                old_status,
                new_status,
                notes,
                changed_at

            )

            VALUES (?, ?, ?, ?, ?)
        """, (

            action_id,

            old_status,

            status,

            notes,

            timestamp

        ))


def get_action_history(
    action_id,
    dataset_id
):

    initialize_database()

    with get_connection() as connection:

        return pd.read_sql_query("""
            SELECT
                h.old_status,
                h.new_status,
                h.notes,
                h.changed_at

            FROM action_history h

            JOIN actions a
                ON h.action_id = a.action_id

            WHERE h.action_id = ?
            AND a.dataset_id = ?

            ORDER BY h.history_id DESC

        """, connection, params=(

            action_id,
            dataset_id

        ))


def calculate_tracker_summary(actions):

    total = len(actions)

    completed = actions[
        actions["status"] == "Completed"
    ]

    return {

        "total_actions": total,

        "pending_actions": int(
            (actions["status"] == "Pending").sum()
        ),

        "approved_actions": int(
            (actions["status"] == "Approved").sum()
        ),

        "in_progress_actions": int(
            (actions["status"] == "In Progress").sum()
        ),

        "completed_actions": len(completed),

        "rejected_actions": int(
            (actions["status"] == "Rejected").sum()
        ),

        "overdue_actions": int(
            actions["is_overdue"].sum()
        ),

        "completion_rate": (
            len(completed) / total * 100
            if total else 0
        ),

        "reported_revenue": float(
            completed["actual_revenue"].sum()
        ),

        "reported_capital_release": float(
            completed[
                "actual_capital_released"
            ].sum()
        ),

        "reported_units_sold": int(
            completed["actual_units_sold"].sum()
        )

    }


if __name__ == "__main__":

    initialize_database()

    print("ACTION TRACKER DATABASE READY")

    print(f"Database location: {DATABASE_PATH}")

    print("SQLite tables created successfully.")
