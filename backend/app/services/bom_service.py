from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

from app.models.bom import BillOfMaterials
from app.models.bom_item import BillOfMaterialsItem
from app.models.product import Product
from app.schemas.bom_schema import BOMCreate


class BOMService:
    @staticmethod
    def _bom_query(db: Session):
        return db.query(BillOfMaterials).options(
            joinedload(
                BillOfMaterials.finished_product
            ),
            joinedload(
                BillOfMaterials.items
            ).joinedload(
                BillOfMaterialsItem.material_product
            ),
        )

    @staticmethod
    def create_bom(
        db: Session,
        payload: BOMCreate,
    ) -> BillOfMaterials:
        finished_product = (
            db.query(Product)
            .filter(
                Product.id
                == payload.finished_product_id
            )
            .first()
        )

        if not finished_product:
            raise HTTPException(
                status_code=404,
                detail="Finished product not found",
            )

        if (
            finished_product.product_type
            != "FINISHED_GOOD"
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "A BOM can only be created for a "
                    "FINISHED_GOOD product"
                ),
            )

        existing_bom = (
            db.query(BillOfMaterials)
            .filter(
                BillOfMaterials.finished_product_id
                == payload.finished_product_id
            )
            .first()
        )

        if existing_bom:
            raise HTTPException(
                status_code=400,
                detail=(
                    "A BOM already exists for this "
                    "finished product"
                ),
            )

        bom = BillOfMaterials(
            name=payload.name.strip(),
            finished_product_id=(
                payload.finished_product_id
            ),
            version=payload.version.strip(),
            is_active=True,
            notes=(
                payload.notes.strip()
                if payload.notes
                else None
            ),
        )

        db.add(bom)
        db.flush()

        try:
            for item_payload in payload.items:
                material_product = (
                    db.query(Product)
                    .filter(
                        Product.id
                        == item_payload.material_product_id
                    )
                    .first()
                )

                if not material_product:
                    raise HTTPException(
                        status_code=404,
                        detail=(
                            "Material product not found: "
                            f"{item_payload.material_product_id}"
                        ),
                    )

                if (
                    material_product.product_type
                    == "FINISHED_GOOD"
                ):
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"{material_product.name} cannot "
                            "be used as a BOM material because "
                            "it is a FINISHED_GOOD"
                        ),
                    )

                bom_item = BillOfMaterialsItem(
                    bom_id=bom.id,
                    material_product_id=(
                        item_payload.material_product_id
                    ),
                    quantity_per_unit=(
                        item_payload.quantity_per_unit
                    ),
                    unit=item_payload.unit.strip(),
                    wastage_percentage=(
                        item_payload.wastage_percentage
                    ),
                )

                db.add(bom_item)

            db.commit()

            return BOMService.get_bom(
                db=db,
                bom_id=bom.id,
            )

        except HTTPException:
            db.rollback()
            raise

        except Exception as error:
            db.rollback()

            raise HTTPException(
                status_code=500,
                detail=(
                    "BOM could not be created: "
                    f"{str(error)}"
                ),
            )

    @staticmethod
    def get_boms(
        db: Session,
    ) -> list[BillOfMaterials]:
        return (
            BOMService._bom_query(db)
            .order_by(
                BillOfMaterials.created_at.desc()
            )
            .all()
        )

    @staticmethod
    def get_bom(
        db: Session,
        bom_id: UUID,
    ) -> BillOfMaterials:
        bom = (
            BOMService._bom_query(db)
            .filter(
                BillOfMaterials.id == bom_id
            )
            .first()
        )

        if not bom:
            raise HTTPException(
                status_code=404,
                detail="BOM not found",
            )

        return bom

    @staticmethod
    def update_bom_status(
        db: Session,
        bom_id: UUID,
        is_active: bool,
    ) -> BillOfMaterials:
        bom = BOMService.get_bom(
            db=db,
            bom_id=bom_id,
        )

        bom.is_active = is_active

        try:
            db.commit()

            return BOMService.get_bom(
                db=db,
                bom_id=bom_id,
            )

        except Exception as error:
            db.rollback()

            raise HTTPException(
                status_code=500,
                detail=(
                    "BOM status could not be updated: "
                    f"{str(error)}"
                ),
            )

    @staticmethod
    def delete_bom(
        db: Session,
        bom_id: UUID,
    ) -> dict:
        bom = BOMService.get_bom(
            db=db,
            bom_id=bom_id,
        )

        try:
            db.delete(bom)
            db.commit()

            return {
                "message": "BOM deleted successfully"
            }

        except Exception as error:
            db.rollback()

            raise HTTPException(
                status_code=500,
                detail=(
                    "BOM could not be deleted: "
                    f"{str(error)}"
                ),
            )

    @staticmethod
    def calculate_material_requirements(
        db: Session,
        bom_id: UUID,
        planned_output_quantity: Decimal,
    ) -> list[dict]:
        if planned_output_quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Planned output quantity must be "
                    "greater than zero"
                ),
            )

        bom = BOMService.get_bom(
            db=db,
            bom_id=bom_id,
        )

        if not bom.is_active:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Cannot calculate using an inactive BOM"
                ),
            )

        requirements: list[dict] = []

        for bom_item in bom.items:
            material = bom_item.material_product

            if not material:
                raise HTTPException(
                    status_code=404,
                    detail=(
                        "BOM material product not found"
                    ),
                )

            quantity_per_unit = Decimal(
                bom_item.quantity_per_unit
            )

            wastage_percentage = Decimal(
                bom_item.wastage_percentage or 0
            )

            base_required_quantity = (
                quantity_per_unit
                * planned_output_quantity
            )

            wastage_quantity = (
                base_required_quantity
                * wastage_percentage
                / Decimal("100")
            )

            total_required_quantity = (
                base_required_quantity
                + wastage_quantity
            )

            requirements.append(
                {
                    "material_product_id": material.id,
                    "material_name": material.name,
                    "material_sku": material.sku,
                    "quantity_per_unit": (
                        quantity_per_unit
                    ),
                    "wastage_percentage": (
                        wastage_percentage
                    ),
                    "planned_output_quantity": (
                        planned_output_quantity
                    ),
                    "base_required_quantity": (
                        base_required_quantity
                    ),
                    "wastage_quantity": (
                        wastage_quantity
                    ),
                    "total_required_quantity": (
                        total_required_quantity
                    ),
                    "unit": bom_item.unit,
                }
            )

        return requirements