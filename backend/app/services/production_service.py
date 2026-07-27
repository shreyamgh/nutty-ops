from app.models.inventory_batch import InventoryBatch

from app.models.production_batch_material import (
    ProductionBatchMaterial,
)
from app.services.inventory_service import (
    InventoryService,
)

from app.models.production_batch import ProductionBatch

from app.models.inventory import Inventory

from app.models.product import Product
from app.models.warehouse import Warehouse

from app.services.bom_service import BOMService
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.schemas.production_schema import ProductionBatchCreate
from sqlalchemy.orm import joinedload

from app.models.bom import BillOfMaterials
from app.models.bom_item import BillOfMaterialsItem


class ProductionService:
    """
    Executes a complete manufacturing transaction.

    Responsibilities
    ----------------
    1. Validate production request
    2. Load active BOM
    3. Calculate material requirements
    4. Lock inventory
    5. Validate stock
    6. Create production batch
    7. Consume raw materials
    8. Create inventory movements
    9. Increase finished goods inventory
    10. Create inventory batch
    11. Commit transaction
    """

    @staticmethod
    def execute_production(
        db: Session,
        payload: ProductionBatchCreate,
    ):
        """
        Execute one complete production transaction.

        Every database change must succeed together or fail together.
        """

        try:
            # Step 1
            ProductionService._validate_request(
                db=db,
                payload=payload,
            )

            # Step 2
            bom = ProductionService._load_active_bom(
                db=db,
                finished_product_id=payload.output_product_id,
            )

            # Step 3
            requirements = (
                ProductionService._calculate_requirements(
                    db=db,
                    bom=bom,
                    output_quantity=Decimal(
                        payload.output_quantity
                    ),
                )
            )

            # Step 4
            inventory_rows = (
                ProductionService._lock_inventory(
                    db=db,
                    warehouse_id=payload.warehouse_id,
                    requirements=requirements,
                )
            )

            # Step 5
            ProductionService._validate_inventory(
                inventory_rows=inventory_rows,
                requirements=requirements,
            )

            # Step 6
            batch = ProductionService._create_batch(
                db=db,
                payload=payload,
            )

            # Step 7
            ProductionService._consume_materials(
                db=db,
                batch=batch,
                inventory_rows=inventory_rows,
                requirements=requirements,
            )

            # Step 8
            ProductionService._create_finished_goods(
                db=db,
                batch=batch,
                payload=payload,
            )

            

            db.commit()
            db.refresh(batch)

            return batch

        except HTTPException:
            db.rollback()
            raise

        except Exception as error:
            db.rollback()

            raise HTTPException(
                status_code=500,
                detail=f"Production failed: {str(error)}",
        )

    @staticmethod
    def _validate_request(
        db: Session,
        payload: ProductionBatchCreate,
    ):
        """
        Validate the production request before any
        manufacturing logic is executed.
        """

        if payload.output_quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="Output quantity must be greater than zero.",
            )

        product = (
            db.query(Product)
            .filter(
                Product.id == payload.output_product_id
            )
            .first()
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Finished product not found.",
        )

        if product.product_type != "FINISHED_GOOD":
            raise HTTPException(
                status_code=400,
                detail=(
                    "Production output must be a FINISHED_GOOD."
                ),
            )

        warehouse = (
            db.query(Warehouse)
            .filter(
                Warehouse.id == payload.warehouse_id
            )
            .first()
        )

        if not warehouse:
            raise HTTPException(
                status_code=404,
                detail="Warehouse not found.",
        )

    @staticmethod
    def _load_active_bom(
        db: Session,
        finished_product_id,
    ):
        """
        Load the active BOM for a finished product.

        Exactly one active BOM must exist.
        """

        active_boms = (
            db.query(BillOfMaterials)
            .options(
                joinedload(
                    BillOfMaterials.finished_product
                ),
                joinedload(
                    BillOfMaterials.items
                ).joinedload(
                    BillOfMaterialsItem.material_product
                ),
            )
            .filter(
                BillOfMaterials.finished_product_id
                == finished_product_id,
                BillOfMaterials.is_active.is_(True),
            )
            .all()
        )

        if not active_boms:
            raise HTTPException(
                status_code=404,
                detail="No active BOM found for this finished product.",
            )

        if len(active_boms) > 1:
            raise HTTPException(
                status_code=409,
                detail=(
                "Multiple active BOMs exist for this finished product. "
                "Only one active BOM is allowed."
                ),
            )

        return active_boms[0]

    @staticmethod
    def _calculate_requirements(
        db: Session,
        bom,
        output_quantity: Decimal,
    ):
        """
        Calculate the material requirements for a production run
        using the existing BOMService logic.
        """

        return BOMService.calculate_material_requirements(
            db=db,
            bom_id=bom.id,
            planned_output_quantity=output_quantity,
        )

    @staticmethod
    def _lock_inventory(
        db: Session,
        warehouse_id,
        requirements,
    ):
        """
        Lock all inventory rows required for this
        production transaction.

        Returns a dictionary:

        {
            material_product_id: Inventory
        }

        Every row is locked using SELECT FOR UPDATE.
        """

        inventory_map = {}

        for requirement in requirements:

            inventory = (
                db.query(Inventory)
                .filter(
                    Inventory.product_id
                    == requirement["material_product_id"],
                    Inventory.warehouse_id
                    == warehouse_id,
                )
                .with_for_update()
                .first()
            )

            inventory_map[
                requirement["material_product_id"]
            ] = inventory

        return inventory_map

    @staticmethod
    def _validate_inventory(
        inventory_rows,
        requirements,
    ):
        """
        Validate that every required material has sufficient stock.

        Assumes inventory rows have already been locked.
        """

        for requirement in requirements:
            product_id = requirement["material_product_id"]

            inventory = inventory_rows.get(product_id)

            if inventory is None:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "No inventory record found for "
                        f"{requirement['material_name']}."
                    ),
                )

            available_quantity = Decimal(
                str(inventory.current_stock)
            )

            required_quantity = Decimal(
                str(requirement["total_required_quantity"])
            )

            if available_quantity < required_quantity:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Insufficient stock for "
                        f"{requirement['material_name']}. "
                        f"Required: {required_quantity}, "
                        f"Available: {available_quantity}"
                    ),
                )

    @staticmethod
    def _create_batch(
        db: Session,
        payload: ProductionBatchCreate,
    ):
        """
        Create the production batch record.

        Inventory is NOT updated here.
        """

        existing = (
            db.query(ProductionBatch)
            .filter(
                ProductionBatch.batch_code
                == payload.batch_code
            )
            .first()
        )

        if existing:
            raise HTTPException(
                status_code=400,
                detail="Batch code already exists.",
        )

        batch = ProductionBatch(
            batch_code=payload.batch_code,

            output_product_id=payload.output_product_id,
            warehouse_id=payload.warehouse_id,

            output_quantity=payload.output_quantity,

            manufactured_date=payload.manufactured_date,
            expiry_date=payload.expiry_date,

            supervisor_name=payload.supervisor_name,
            note=payload.note,

            status="completed",
            batch_status="ACTIVE",
        )

        db.add(batch)
        db.flush()

        return batch


    @staticmethod
    def _consume_materials(
        db: Session,
        batch,
        inventory_rows,
        requirements,
    ):
        """
        Consume raw materials for the production batch.

        Inventory updates and movement creation are delegated to
        InventoryService.
        """

        for requirement in requirements:

            product_id = requirement["material_product_id"]

            quantity_used = Decimal(
                  requirement["total_required_quantity"]
            )

            inventory = inventory_rows[product_id]

            InventoryService.adjust_stock(
                db=db,
                product_id=product_id,
                warehouse_id=inventory.warehouse_id,
                change_quantity=-quantity_used,
                movement_type="PRODUCTION_CONSUMPTION",
                reference_type="PRODUCTION_BATCH",
                reference_id=str(batch.id),
                note=(
                    f"Material consumed for batch "
                    f"{batch.batch_code}"
                ),
                inventory=inventory,
                allow_create=False,
            )

            batch_material = ProductionBatchMaterial(
                batch_id=batch.id,
                product_id=product_id,
                quantity_used=quantity_used,
            )

            db.add(batch_material)

        db.flush()

    @staticmethod
    def _create_finished_goods(
        db: Session,
        batch,
        payload,
    ):
        """
        Add finished goods to inventory and create the
        corresponding inventory batch.

        Inventory movement is automatically recorded by
        InventoryService.adjust_stock().
        """

        inventory, _ = InventoryService.adjust_stock(
            db=db,
            product_id=payload.output_product_id,
            warehouse_id=payload.warehouse_id,
            change_quantity=Decimal(
                str(payload.output_quantity)
            ),
            movement_type="PRODUCTION_OUTPUT",
            reference_type="PRODUCTION_BATCH",
            reference_id=str(batch.id),
            note=(
                f"Finished goods produced from "
                f"batch {batch.batch_code}"
            ),
            allow_create=True,
        )

        inventory_batch = InventoryBatch(
            production_batch_id=batch.id,
            product_id=payload.output_product_id,
            warehouse_id=payload.warehouse_id,

            batch_code=batch.batch_code,

            available_quantity=payload.output_quantity,

            manufactured_date=payload.manufactured_date,
            expiry_date=payload.expiry_date,

            status="ACTIVE",
        )

        db.add(inventory_batch)
        db.flush()

        return inventory_batch

    @staticmethod
    def _record_inventory_movements(
        db,
        batch,
        payload,
        requirements,
    ):
        """
        Inventory movements are now handled by
        InventoryService.adjust_stock().

        This method exists temporarily for backward
        compatibility and can be removed once the
        production workflow is fully migrated.
        """
        return