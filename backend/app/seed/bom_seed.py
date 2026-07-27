from decimal import Decimal

from app.models.bom import BillOfMaterials
from app.models.bom_item import BillOfMaterialsItem
from app.models.product import Product


def run(db):
    print("Seeding BOMs...")

    finished_product = (
        db.query(Product)
        .filter(Product.sku == "FG-001")
        .first()
    )

    if finished_product is None:
        print("  Finished product not found.")
        return

    existing = (
        db.query(BillOfMaterials)
        .filter(
            BillOfMaterials.finished_product_id == finished_product.id
        )
        .first()
    )

    if existing:
        print("  ✓ BOM already exists for Classic Peanut Butter")
        return

    bom = BillOfMaterials(
        name="Classic Peanut Butter BOM",
        finished_product_id=finished_product.id,
        version="1.0",
        is_active=True,
        notes="Seeded BOM",
    )

    db.add(bom)
    db.flush()

    MATERIALS = [
        ("RM-001", Decimal("0.50"), "kg"),
        ("PKG-001", Decimal("1"), "piece"),
        ("PKG-002", Decimal("1"), "piece"),
        ("PKG-003", Decimal("1"), "piece"),
    ]

    for sku, qty, unit in MATERIALS:

        material = (
            db.query(Product)
            .filter(Product.sku == sku)
            .first()
        )

        if material is None:
            continue

        db.add(
            BillOfMaterialsItem(
                bom_id=bom.id,
                material_product_id=material.id,
                quantity_per_unit=qty,
                unit=unit,
                wastage_percentage=Decimal("0"),
            )
        )

    db.commit()

    print("  + Created BOM: Classic Peanut Butter")

    print("BOMs seeded.")