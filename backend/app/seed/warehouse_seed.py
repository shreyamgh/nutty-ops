from app.models.warehouse import Warehouse


WAREHOUSES = [
    {
        "name": "Lucknow Factory",
        "location": "Lucknow, Uttar Pradesh",
    },
    {
        "name": "Lucknow Finished Goods Warehouse",
        "location": "Lucknow, Uttar Pradesh",
    },
    {
        "name": "Delhi Distribution Warehouse",
        "location": "Delhi",
    },
]


def run(db):
    print("Seeding warehouses...")

    for warehouse_data in WAREHOUSES:
        existing = (
            db.query(Warehouse)
            .filter(
                Warehouse.name == warehouse_data["name"]
            )
            .first()
        )

        if existing:
            print(
                f"  ✓ Warehouse already exists: "
                f"{existing.name}"
            )
            continue

        warehouse = Warehouse(**warehouse_data)

        db.add(warehouse)

        print(
            f"  + Created warehouse: "
            f"{warehouse_data['name']}"
        )

    db.commit()

    print("Warehouses seeded.")