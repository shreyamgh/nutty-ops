from app.models.category import Category


CATEGORIES = [
    {"name": "Raw Materials"},
    {"name": "Packaging"},
    {"name": "Finished Goods"},
    {"name": "Snacks"},
]


def run(db):
    print("Seeding categories...")

    for category_data in CATEGORIES:

        existing = (
            db.query(Category)
            .filter(
                Category.name == category_data["name"]
            )
            .first()
        )

        if existing:
            print(
                f"  ✓ Category already exists: "
                f"{existing.name}"
            )
            continue

        category = Category(**category_data)

        db.add(category)

        print(
            f"  + Created category: "
            f"{category.name}"
        )

    db.commit()

    print("Categories seeded.")