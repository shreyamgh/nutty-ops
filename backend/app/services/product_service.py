from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.inventory_movement import InventoryMovement
from app.models.product import Product
from app.schemas.product_schema import (
    ProductCreate,
    ProductUpdate,
)


class ProductService:
    VALID_PRODUCT_TYPES = {
        "RAW_MATERIAL",
        "FINISHED_GOOD",
        "PACKAGING",
        "SEMI_FINISHED",
    }

    @staticmethod
    def create_product(
        db: Session,
        payload: ProductCreate,
    ) -> Product:
        existing_product = (
            db.query(Product)
            .filter(Product.sku == payload.sku)
            .first()
        )

        if existing_product:
            raise HTTPException(
                status_code=400,
                detail="A product with this SKU already exists",
            )

        product = Product(
            name=payload.name,
            sku=payload.sku,
            category=payload.category,
            product_type=payload.product_type,
            price=payload.price,
            stock_quantity=payload.stock_quantity,
            reorder_level=payload.reorder_level,
        )

        try:
            db.add(product)
            db.commit()
            db.refresh(product)

            return product

        except Exception as error:
            db.rollback()

            raise HTTPException(
                status_code=500,
                detail=f"Product could not be created: {str(error)}",
            )

    @staticmethod
    def get_products(
        db: Session,
        product_type: str | None = None,
        search: str | None = None,
    ) -> list[Product]:
        query = db.query(Product)

        if product_type:
            normalized_type = product_type.strip().upper()

            if normalized_type not in ProductService.VALID_PRODUCT_TYPES:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid product type",
                )

            query = query.filter(
                Product.product_type == normalized_type
            )

        if search:
            normalized_search = search.strip()

            if normalized_search:
                search_pattern = f"%{normalized_search}%"

                query = query.filter(
                    or_(
                        Product.name.ilike(search_pattern),
                        Product.sku.ilike(search_pattern),
                        Product.category.ilike(search_pattern),
                    )
                )

        return query.order_by(Product.name.asc()).all()

    @staticmethod
    def get_low_stock_products(
        db: Session,
    ) -> list[Product]:
        return (
            db.query(Product)
            .filter(
                Product.stock_quantity
                <= Product.reorder_level
            )
            .order_by(Product.stock_quantity.asc())
            .all()
        )

    @staticmethod
    def get_product(
        db: Session,
        product_id: UUID,
    ) -> Product:
        product = (
            db.query(Product)
            .filter(Product.id == product_id)
            .first()
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found",
            )

        return product

    @staticmethod
    def update_product(
        db: Session,
        product_id: UUID,
        payload: ProductUpdate,
    ) -> Product:
        product = ProductService.get_product(
            db=db,
            product_id=product_id,
        )

        update_data = payload.model_dump(
            exclude_unset=True
        )

        if not update_data:
            raise HTTPException(
                status_code=400,
                detail="No product fields were provided",
            )

        new_sku = update_data.get("sku")

        if new_sku and new_sku != product.sku:
            existing_product = (
                db.query(Product)
                .filter(
                    Product.sku == new_sku,
                    Product.id != product_id,
                )
                .first()
            )

            if existing_product:
                raise HTTPException(
                    status_code=400,
                    detail="A product with this SKU already exists",
                )

        for field_name, value in update_data.items():
            setattr(product, field_name, value)

        try:
            db.commit()
            db.refresh(product)

            return product

        except Exception as error:
            db.rollback()

            raise HTTPException(
                status_code=500,
                detail=f"Product could not be updated: {str(error)}",
            )

    @staticmethod
    def update_product_stock(
        db: Session,
        product_id: UUID,
        new_stock_quantity: int,
    ) -> dict:
        product = ProductService.get_product(
            db=db,
            product_id=product_id,
        )

        old_stock_quantity = product.stock_quantity
        change_quantity = (
            new_stock_quantity - old_stock_quantity
        )

        product.stock_quantity = new_stock_quantity

        inventory_movement = InventoryMovement(
            product_id=product.id,
            change_quantity=change_quantity,
            movement_type="manual_adjustment",
            note=(
                f"Manual stock adjustment from "
                f"{old_stock_quantity} to "
                f"{new_stock_quantity}"
            ),
        )

        try:
            db.add(inventory_movement)
            db.commit()
            db.refresh(product)

            return {
                "message": "Stock updated successfully",
                "product_id": product.id,
                "name": product.name,
                "stock_quantity": product.stock_quantity,
                "reorder_level": product.reorder_level,
                "is_low_stock": (
                    product.stock_quantity
                    <= product.reorder_level
                ),
            }

        except Exception as error:
            db.rollback()

            raise HTTPException(
                status_code=500,
                detail=f"Stock could not be updated: {str(error)}",
            )

    @staticmethod
    def delete_product(
        db: Session,
        product_id: UUID,
    ) -> dict:
        product = ProductService.get_product(
            db=db,
            product_id=product_id,
        )

        try:
            db.delete(product)
            db.commit()

            return {
                "message": "Product deleted successfully"
            }

        except Exception:
            db.rollback()

            raise HTTPException(
                status_code=409,
                detail=(
                    "Product cannot be deleted because it is "
                    "referenced by inventory, orders, production, "
                    "a BOM, or another business transaction"
                ),
            )