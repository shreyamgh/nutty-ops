from decimal import Decimal

from app.models.product import Product
from app.models.warehouse import Warehouse
from app.services.inventory_service import InventoryService


OPENING_STOCK = {
    "RM-001": Decimal("1000"),
    "PKG-001": Decimal("1000"),
    "PKG-002": Decimal("1000"),
    "PKG-003": Decimal("3000"),
    "FG-001": Decimal("100"),
    "FG-002": Decimal("75"),
    "FG-003": Decimal("50"),
}


def run(db):
    print("Seeding opening inventory...")

    warehouses = db.query(Warehouse).all()

    for warehouse in warehouses:

        print(f"  Warehouse: {warehouse.name}")

        for product_sku, quantity in OPENING_STOCK.items():


            product = (
                db.query(Product)
                .filter(Product.sku == product_sku)
                .first()
            )

            if product is None:
                continue

            inventory = (
                InventoryService.get_locked_inventory(
                    db=db,
                    product_id=product.id,
                    warehouse_id=warehouse.id,
                )
            )

            if inventory is not None:
                print(
                    f"    ✓ Inventory already exists: "
                    f"{product.name}"
                )
                continue

            InventoryService.adjust_stock(
                db=db,
                product_id=product.id,
                warehouse_id=warehouse.id,
                change_quantity=quantity,
                movement_type="INWARD",
                reference_type="OPENING_STOCK",
                reference_id="DEMO-SEED",
                note="Opening stock seeded",
                allow_create=True,
            )

            print(
                f"    + Added {quantity} "
                f"{product.name}"
            )

    db.commit()

    print("Opening inventory seeded.")