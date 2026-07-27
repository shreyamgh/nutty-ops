from decimal import Decimal, ROUND_FLOOR

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.bom import BillOfMaterials
from app.models.inventory import Inventory
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.schemas.smart_manufacturing_schema import (
    ProductionPlanRequest,
)


class SmartManufacturingService:
    ALLOWED_MATERIAL_TYPES = {
        "RAW_MATERIAL",
        "PACKAGING",
        "SEMI_FINISHED",
    }

    @staticmethod
    def create_production_plan(
        db: Session,
        payload: ProductionPlanRequest,
    ) -> dict:
        output_product = (
            db.query(Product)
            .filter(Product.id == payload.output_product_id)
            .first()
        )

        if not output_product:
            raise HTTPException(
                status_code=404,
                detail="Output product not found",
            )

        if output_product.product_type != "FINISHED_GOOD":
            raise HTTPException(
                status_code=400,
                detail=(
                    "Production output must have product type "
                    "FINISHED_GOOD"
                ),
            )

        warehouse = (
            db.query(Warehouse)
            .filter(Warehouse.id == payload.warehouse_id)
            .first()
        )

        if not warehouse:
            raise HTTPException(
                status_code=404,
                detail="Warehouse not found",
            )

        bom = (
            db.query(BillOfMaterials)
            .filter(
                BillOfMaterials.finished_product_id
                == payload.output_product_id,
                BillOfMaterials.is_active.is_(True),
            )
            .first()
        )

        if not bom:
            raise HTTPException(
                status_code=404,
                detail=(
                    "No active BOM exists for the selected "
                    "finished product"
                ),
            )

        if not bom.items:
            raise HTTPException(
                status_code=400,
                detail="The active BOM contains no materials",
            )

        planned_output = Decimal(
            payload.planned_output_quantity
        )

        material_plans = []
        maximum_outputs = []
        shortage_count = 0

        for bom_item in bom.items:
            material_product = (
                db.query(Product)
                .filter(
                    Product.id
                    == bom_item.material_product_id
                )
                .first()
            )

            if not material_product:
                raise HTTPException(
                    status_code=404,
                    detail=(
                        "A material product referenced by the BOM "
                        "could not be found"
                    ),
                )

            if (
                material_product.product_type
                not in SmartManufacturingService.ALLOWED_MATERIAL_TYPES
            ):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"{material_product.name} cannot be used as "
                        f"a BOM material because its product type is "
                        f"{material_product.product_type}"
                    ),
                )

            quantity_per_unit = Decimal(
                bom_item.quantity_per_unit
            )

            wastage_percentage = Decimal(
                bom_item.wastage_percentage or 0
            )

            effective_quantity_per_unit = (
                quantity_per_unit
                * (
                    Decimal("1")
                    + wastage_percentage / Decimal("100")
                )
            )

            base_required_quantity = (
                quantity_per_unit * planned_output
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

            inventory = (
                db.query(Inventory)
                .filter(
                    Inventory.product_id
                    == material_product.id,
                    Inventory.warehouse_id
                    == payload.warehouse_id,
                )
                .first()
            )

            available_quantity = Decimal(
                inventory.current_stock
                if inventory
                else 0
            )

            shortage_quantity = max(
                total_required_quantity
                - available_quantity,
                Decimal("0"),
            )

            stock_after_production = (
                available_quantity
                - total_required_quantity
            )

            has_sufficient_stock = (
                shortage_quantity == Decimal("0")
            )

            if not has_sufficient_stock:
                shortage_count += 1

            if effective_quantity_per_unit > 0:
                maximum_for_material = int(
                    (
                        available_quantity
                        / effective_quantity_per_unit
                    ).to_integral_value(
                        rounding=ROUND_FLOOR
                    )
                )
            else:
                maximum_for_material = 0

            maximum_outputs.append(maximum_for_material)

            material_plans.append(
                {
                    "material_product_id": material_product.id,
                    "material_name": material_product.name,
                    "material_sku": material_product.sku,
                    "product_type": (
                        material_product.product_type
                    ),
                    "unit": bom_item.unit,
                    "quantity_per_unit": quantity_per_unit,
                    "wastage_percentage": (
                        wastage_percentage
                    ),
                    "base_required_quantity": (
                        base_required_quantity
                    ),
                    "wastage_quantity": wastage_quantity,
                    "total_required_quantity": (
                        total_required_quantity
                    ),
                    "available_quantity": (
                        available_quantity
                    ),
                    "shortage_quantity": shortage_quantity,
                    "stock_after_production": (
                        stock_after_production
                    ),
                    "has_sufficient_stock": (
                        has_sufficient_stock
                    ),
                }
            )

        maximum_producible_quantity = (
            min(maximum_outputs)
            if maximum_outputs
            else 0
        )

        return {
            "bom_id": bom.id,
            "bom_name": bom.name,
            "bom_version": bom.version,
            "output_product_id": output_product.id,
            "output_product_name": output_product.name,
            "output_product_sku": output_product.sku,
            "warehouse_id": warehouse.id,
            "planned_output_quantity": (
                payload.planned_output_quantity
            ),
            "can_produce": shortage_count == 0,
            "maximum_producible_quantity": (
                maximum_producible_quantity
            ),
            "shortage_count": shortage_count,
            "materials": material_plans,
        }