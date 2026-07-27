from app.database.db import SessionLocal

from app.seed import (
    company_seed,
    warehouse_seed,
    category_seed,
    product_seed,
    inventory_seed,
    bom_seed,
    supplier_seed,
    retailer_seed,
    production_seed,
    purchase_seed,
    sales_seed,
)


SEEDERS = [
    company_seed.run,
    warehouse_seed.run,
    category_seed.run,
    product_seed.run,
    inventory_seed.run,
    bom_seed.run,
    supplier_seed.run,
    retailer_seed.run,
    production_seed.run,
    purchase_seed.run,
    sales_seed.run,
]


def main() -> None:
    db = SessionLocal()

    try:
        print("Starting Nutty Ops demo seeder...")

        for seeder in SEEDERS:
            seeder(db)

        print("Nutty Ops demo seeder completed.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()