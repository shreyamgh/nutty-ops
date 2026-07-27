from decimal import Decimal, InvalidOperation
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.inventory import Inventory
from app.models.inventory_movement import InventoryMovement


class InventoryService:
    """
    Shared inventory mutation logic.

    Important:
    These methods flush database changes but do not commit them.
    The calling service or route owns the transaction boundary.
    """

    VALID_MOVEMENT_TYPES = {
        "INWARD",
        "OUTWARD",
        "TRANSFER",
        "PRODUCTION_CONSUMPTION",
        "PRODUCTION_OUTPUT",
        "RETURN",
        "DAMAGED",
        "ADJUSTMENT",
    }

    @staticmethod
    def _to_decimal(
        value,
        field_name: str = "quantity",
    ) -> Decimal:
        try:
            return Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            raise HTTPException(
                status_code=400,
                detail=f"{field_name} must be a valid number.",
            )

    @staticmethod
    def get_locked_inventory(
        db: Session,
        product_id: UUID,
        warehouse_id: UUID,
    ) -> Inventory | None:
        """
        Retrieve and lock an existing inventory row.

        The lock remains active until the surrounding transaction
        is committed or rolled back.
        """

        return (
            db.query(Inventory)
            .filter(
                Inventory.product_id == product_id,
                Inventory.warehouse_id == warehouse_id,
            )
            .with_for_update()
            .first()
        )

    @staticmethod
    def get_or_create_inventory(
        db: Session,
        product_id: UUID,
        warehouse_id: UUID,
        lock_existing: bool = True,
    ) -> Inventory:
        """
        Return an inventory row for a product and warehouse.

        Existing rows may be locked for update. Missing rows are
        created with zero stock.

        This method flushes but does not commit.
        """

        query = db.query(Inventory).filter(
            Inventory.product_id == product_id,
            Inventory.warehouse_id == warehouse_id,
        )

        if lock_existing:
            query = query.with_for_update()

        inventory = query.first()

        if inventory is not None:
            return inventory

        inventory = Inventory(
            product_id=product_id,
            warehouse_id=warehouse_id,
            current_stock=Decimal("0"),
        )

        db.add(inventory)
        db.flush()

        return inventory

    @staticmethod
    def record_movement(
        db: Session,
        product_id: UUID,
        warehouse_id: UUID,
        change_quantity: Decimal,
        movement_type: str,
        reference_type: str | None = None,
        reference_id: str | None = None,
        note: str | None = None,
    ) -> InventoryMovement:
        """
        Create an inventory movement without changing stock.

        Normally this is called internally by adjust_stock().
        """

        if movement_type not in InventoryService.VALID_MOVEMENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Invalid movement type.",
            )

        quantity = InventoryService._to_decimal(
            change_quantity,
            "Change quantity",
        )

        if quantity == 0:
            raise HTTPException(
                status_code=400,
                detail="Change quantity cannot be zero.",
            )

        movement = InventoryMovement(
            product_id=product_id,
            warehouse_id=warehouse_id,
            change_quantity=quantity,
            movement_type=movement_type,
            reference_type=reference_type,
            reference_id=reference_id,
            note=note,
        )

        db.add(movement)
        db.flush()

        return movement

    @staticmethod
    def adjust_stock(
        db: Session,
        product_id: UUID,
        warehouse_id: UUID,
        change_quantity: Decimal,
        movement_type: str,
        reference_type: str | None = None,
        reference_id: str | None = None,
        note: str | None = None,
        inventory: Inventory | None = None,
        allow_create: bool = True,
    ) -> tuple[Inventory, InventoryMovement]:
        """
        Apply an inventory change and create its audit movement.

        Positive quantity adds stock.
        Negative quantity removes stock.

        This method flushes but does not commit.
        """

        quantity = InventoryService._to_decimal(
            change_quantity,
            "Change quantity",
        )

        if quantity == 0:
            raise HTTPException(
                status_code=400,
                detail="Change quantity cannot be zero.",
            )

        if movement_type not in InventoryService.VALID_MOVEMENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Invalid movement type.",
            )

        if inventory is None:
            if allow_create:
                inventory = (
                    InventoryService.get_or_create_inventory(
                        db=db,
                        product_id=product_id,
                        warehouse_id=warehouse_id,
                    )
                )
            else:
                inventory = (
                    InventoryService.get_locked_inventory(
                        db=db,
                        product_id=product_id,
                        warehouse_id=warehouse_id,
                    )
                )

                if inventory is None:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "No inventory record exists for this "
                            "product and warehouse."
                        ),
                    )

        if (
            inventory.product_id != product_id
            or inventory.warehouse_id != warehouse_id
        ):
            raise HTTPException(
                status_code=500,
                detail=(
                    "Provided inventory row does not match the "
                    "requested product and warehouse."
                ),
            )

        current_stock = InventoryService._to_decimal(
            inventory.current_stock,
            "Current stock",
        )

        new_stock = current_stock + quantity

        if new_stock < 0:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Stock cannot go negative. "
                    f"Available: {current_stock}, "
                    f"requested change: {quantity}."
                ),
            )

        inventory.current_stock = new_stock

        movement = InventoryService.record_movement(
            db=db,
            product_id=product_id,
            warehouse_id=warehouse_id,
            change_quantity=quantity,
            movement_type=movement_type,
            reference_type=reference_type,
            reference_id=reference_id,
            note=note,
        )

        db.flush()

        return inventory, movement