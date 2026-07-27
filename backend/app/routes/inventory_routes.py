from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.db import SessionLocal
from app.models.inventory import Inventory
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.models.inventory_movement import InventoryMovement
from app.schemas.inventory_schema import (
    InventoryAdjust,
    InventoryResponse,
    InventoryTransfer,
)
from app.services.notification_service import (
    create_low_stock_notification,
    create_transfer_notification,
)

router = APIRouter(prefix="/inventory", tags=["Inventory"])


VALID_MOVEMENT_TYPES = [
    "INWARD",
    "OUTWARD",
    "TRANSFER",
    "PRODUCTION_CONSUMPTION",
    "PRODUCTION_OUTPUT",
    "RETURN",
    "DAMAGED",
    "ADJUSTMENT",
]


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=list[InventoryResponse])
def get_inventory(db: Session = Depends(get_db)):
    return db.query(Inventory).all()


@router.post("/adjust", response_model=InventoryResponse)
def adjust_inventory(
    data: InventoryAdjust,
    db: Session = Depends(get_db),
):
    if data.movement_type not in VALID_MOVEMENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Invalid movement type",
        )

    product = (
        db.query(Product)
        .filter(Product.id == data.product_id)
        .first()
    )

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    warehouse = (
        db.query(Warehouse)
        .filter(Warehouse.id == data.warehouse_id)
        .first()
    )

    if not warehouse:
        raise HTTPException(
            status_code=404,
            detail="Warehouse not found",
        )

    inventory = (
        db.query(Inventory)
        .filter(
            Inventory.product_id == data.product_id,
            Inventory.warehouse_id == data.warehouse_id,
        )
        .first()
    )

    if not inventory:
        inventory = Inventory(
            product_id=data.product_id,
            warehouse_id=data.warehouse_id,
            current_stock=0,
        )

        db.add(inventory)
        db.flush()

    new_stock = inventory.current_stock + data.change_quantity

    if new_stock < 0:
        raise HTTPException(
            status_code=400,
            detail="Stock cannot go negative",
        )

    inventory.current_stock = new_stock

    movement = InventoryMovement(
        product_id=data.product_id,
        warehouse_id=data.warehouse_id,
        change_quantity=data.change_quantity,
        movement_type=data.movement_type,
        reference_type=data.reference_type,
        reference_id=data.reference_id,
        note=data.note,
    )

    db.add(movement)
    db.commit()
    db.refresh(inventory)

    # Create an automatic low-stock notification.
    # Notification failure should not reverse a successful stock adjustment.
    if inventory.current_stock <= product.reorder_level:
        try:
            create_low_stock_notification(
                db=db,
                product_name=product.name,
                current_stock=inventory.current_stock,
                reorder_level=product.reorder_level,
                warehouse_name=warehouse.name,
            )
        except Exception as error:
            db.rollback()
            print(
                "Warning: Low-stock notification could not be created:",
                error,
            )

    return inventory


@router.post("/transfer")
def transfer_inventory(
    data: InventoryTransfer,
    db: Session = Depends(get_db),
):
    if data.quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Transfer quantity must be greater than 0",
        )

    if data.from_warehouse_id == data.to_warehouse_id:
        raise HTTPException(
            status_code=400,
            detail="Source and destination warehouses cannot be same",
        )

    product = (
        db.query(Product)
        .filter(Product.id == data.product_id)
        .first()
    )

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    from_warehouse = (
        db.query(Warehouse)
        .filter(Warehouse.id == data.from_warehouse_id)
        .first()
    )

    if not from_warehouse:
        raise HTTPException(
            status_code=404,
            detail="Source warehouse not found",
        )

    to_warehouse = (
        db.query(Warehouse)
        .filter(Warehouse.id == data.to_warehouse_id)
        .first()
    )

    if not to_warehouse:
        raise HTTPException(
            status_code=404,
            detail="Destination warehouse not found",
        )

    from_inventory = (
        db.query(Inventory)
        .filter(
            Inventory.product_id == data.product_id,
            Inventory.warehouse_id == data.from_warehouse_id,
        )
        .first()
    )

    if not from_inventory:
        raise HTTPException(
            status_code=400,
            detail="No source inventory found",
        )

    if from_inventory.current_stock < data.quantity:
        raise HTTPException(
            status_code=400,
            detail=(
                "Not enough stock in source warehouse. "
                f"Available: {from_inventory.current_stock}"
            ),
        )

    to_inventory = (
        db.query(Inventory)
        .filter(
            Inventory.product_id == data.product_id,
            Inventory.warehouse_id == data.to_warehouse_id,
        )
        .first()
    )

    if not to_inventory:
        to_inventory = Inventory(
            product_id=data.product_id,
            warehouse_id=data.to_warehouse_id,
            current_stock=0,
        )

        db.add(to_inventory)
        db.flush()

    from_inventory.current_stock -= data.quantity
    to_inventory.current_stock += data.quantity

    transfer_reference = (
        data.reference_id or "warehouse-transfer"
    )

    outward_movement = InventoryMovement(
        product_id=data.product_id,
        warehouse_id=data.from_warehouse_id,
        change_quantity=-data.quantity,
        movement_type="TRANSFER",
        reference_type="TRANSFER_OUT",
        reference_id=transfer_reference,
        note=(
            data.note
            or f"Transferred to warehouse {to_warehouse.name}"
        ),
    )

    inward_movement = InventoryMovement(
        product_id=data.product_id,
        warehouse_id=data.to_warehouse_id,
        change_quantity=data.quantity,
        movement_type="TRANSFER",
        reference_type="TRANSFER_IN",
        reference_id=transfer_reference,
        note=(
            data.note
            or f"Transferred from warehouse {from_warehouse.name}"
        ),
    )

    db.add(outward_movement)
    db.add(inward_movement)

    db.commit()
    db.refresh(from_inventory)
    db.refresh(to_inventory)

    # Create a transfer-completed notification.
    try:
        create_transfer_notification(
            db=db,
            product_name=product.name,
            quantity=data.quantity,
            source_warehouse=from_warehouse.name,
            destination_warehouse=to_warehouse.name,
        )
    except Exception as error:
        db.rollback()
        print(
            "Warning: Transfer notification could not be created:",
            error,
        )

    # Check whether the source warehouse became low on stock.
    if from_inventory.current_stock <= product.reorder_level:
        try:
            create_low_stock_notification(
                db=db,
                product_name=product.name,
                current_stock=from_inventory.current_stock,
                reorder_level=product.reorder_level,
                warehouse_name=from_warehouse.name,
            )
        except Exception as error:
            db.rollback()
            print(
                "Warning: Low-stock notification could not be created:",
                error,
            )

    return {
        "message": "Inventory transferred successfully",
        "product_id": data.product_id,
        "from_warehouse_id": data.from_warehouse_id,
        "to_warehouse_id": data.to_warehouse_id,
        "quantity": data.quantity,
        "source_stock_remaining": from_inventory.current_stock,
        "destination_stock": to_inventory.current_stock,
    }