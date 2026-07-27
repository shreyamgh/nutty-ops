import argparse
import subprocess
import sys

from sqlalchemy import inspect, text

from app.database.db import SessionLocal


# Business/demo tables that may be cleared.
# Tables absent from the current database are safely ignored.
RESET_TABLES = [
    # Sales transactions
    "order_batch_allocations",
    "order_items",
    "orders",

    # Procurement transactions
    "goods_receipt_items",
    "goods_receipts",
    "purchase_order_items",
    "purchase_orders",

    # Manufacturing transactions
    "production_batch_materials",
    "inventory_batches",
    "production_batches",

    # Inventory
    "inventory_movements",
    "inventory",

    # BOM
    "bill_of_materials_items",
    "bills_of_materials",

    # Field sales and notifications
    "retail_visits",
    "notifications",

    # Master data
    "products",
    "categories",
    "warehouses",
    "suppliers",
    "retailers",
    "sales_reps",
]


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Reset Nutty Ops demo data and rerun canonical seeders."
    )

    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Confirm deletion of demo business data.",
    )

    return parser.parse_args()


def reset_demo_data() -> None:
    db = SessionLocal()

    try:
        engine = db.get_bind()
        inspector = inspect(engine)

        existing_tables = set(inspector.get_table_names())
        tables_to_reset = [
            table_name
            for table_name in RESET_TABLES
            if table_name in existing_tables
        ]

        if not tables_to_reset:
            print("No matching demo tables were found.")
            return

        quoted_tables = ", ".join(
            f'"{table_name}"'
            for table_name in tables_to_reset
        )

        print("\nResetting demo data...")
        print(f"Tables found: {len(tables_to_reset)}")

        # PostgreSQL handles foreign-key dependencies through CASCADE.
        # The entire truncate is performed as one database transaction.
        db.execute(
            text(
                f"""
                TRUNCATE TABLE {quoted_tables}
                RESTART IDENTITY
                CASCADE
                """
            )
        )

        db.commit()

        print("Demo business data cleared successfully.")

    except Exception:
        db.rollback()
        print("\nDemo reset failed. Database changes were rolled back.")
        raise

    finally:
        db.close()


def run_seeders() -> None:
    print("\nRunning canonical seeders...")

    subprocess.run(
        [sys.executable, "-m", "app.seed.seed"],
        check=True,
    )

    print("Canonical demo data seeded successfully.")


def main() -> None:
    args = parse_arguments()

    if not args.confirm:
        print("\nDemo reset cancelled.")
        print("No database changes were made.")
        print("\nTo execute the reset, run:")
        print("python -m app.scripts.demo_reset --confirm")
        return

    print("\nWARNING: This will delete Nutty Ops demo business data.")
    print("Users and Alembic migration history will be preserved.")

    reset_demo_data()
    run_seeders()

    print("\n======================================")
    print("Nutty Ops demo reset completed.")
    print("======================================")


if __name__ == "__main__":
    main()