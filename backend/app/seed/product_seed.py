from decimal import Decimal

from app.models.product import Product


PRODUCTS = [
    # -----------------------------
    # Raw Materials
    # -----------------------------
    {
        "name": "Raw Peanuts",
        "sku": "RM-001",
        "category": "Raw Materials",
        "product_type": "RAW_MATERIAL",
        "price": Decimal("120.00"),
        "stock_quantity": 0,
        "reorder_level": 500,
    },
    {
        "name": "Glass Jar",
        "sku": "PKG-001",
        "category": "Packaging",
        "product_type": "PACKAGING",
        "price": Decimal("18.00"),
        "stock_quantity": 0,
        "reorder_level": 200,
    },
    {
        "name": "Plastic Lid",
        "sku": "PKG-002",
        "category": "Packaging",
        "product_type": "PACKAGING",
        "price": Decimal("3.00"),
        "stock_quantity": 0,
        "reorder_level": 500,
    },
    {
        "name": "Label",
        "sku": "PKG-003",
        "category": "Packaging",
        "product_type": "PACKAGING",
        "price": Decimal("1.50"),
        "stock_quantity": 0,
        "reorder_level": 1000,
    },

    # -----------------------------
    # Finished Goods
    # -----------------------------
    {
        "name": "Classic Peanut Butter",
        "sku": "FG-001",
        "category": "Finished Goods",
        "product_type": "FINISHED_GOOD",
        "price": Decimal("299.00"),
        "stock_quantity": 0,
        "reorder_level": 50,
    },
    {
        "name": "Crunchy Peanut Butter",
        "sku": "FG-002",
        "category": "Finished Goods",
        "product_type": "FINISHED_GOOD",
        "price": Decimal("329.00"),
        "stock_quantity": 0,
        "reorder_level": 50,
    },
    {
        "name": "Natural Peanut Butter",
        "sku": "FG-003",
        "category": "Finished Goods",
        "product_type": "FINISHED_GOOD",
        "price": Decimal("349.00"),
        "stock_quantity": 0,
        "reorder_level": 50,
    },
]


def run(db):
    print("Seeding products...")

    for product_data in PRODUCTS:

        existing = (
            db.query(Product)
            .filter(Product.sku == product_data["sku"])
            .first()
        )

        if existing:
            print(f"  ✓ Product already exists: {existing.name}")
            continue

        product = Product(**product_data)

        db.add(product)

        print(f"  + Created product: {product.name}")

    db.commit()

    print("Products seeded.")