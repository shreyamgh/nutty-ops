from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.db import SessionLocal

from app.models.product import Product
from app.models.warehouse import Warehouse
from app.models.inventory import Inventory
from app.models.inventory_movement import InventoryMovement
from app.models.production_batch import ProductionBatch
from app.models.production_batch_material import ProductionBatchMaterial
from app.models.inventory_batch import InventoryBatch

from app.schemas.production_schema import ProductionBatchCreate, ProductionBatchResponse

router = APIRouter(prefix="/production", tags=["Production"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/batches", response_model=ProductionBatchResponse)
def create_production_batch(data: ProductionBatchCreate, db: Session = Depends(get_db)):

    existing_batch = (
        db.query(ProductionBatch)
        .filter(ProductionBatch.batch_code == data.batch_code)
        .first()
    )

    if existing_batch:
        raise HTTPException(status_code=400, detail="Batch code already exists")

    warehouse = db.query(Warehouse).filter(Warehouse.id == data.warehouse_id).first()

    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")

    output_product = db.query(Product).filter(Product.id == data.output_product_id).first()

    if not output_product:
        raise HTTPException(status_code=404, detail="Output product not found")

    if data.output_quantity <= 0:
        raise HTTPException(status_code=400, detail="Output quantity must be greater than 0")

    if not data.materials:
        raise HTTPException(status_code=400, detail="At least one material is required")

    for material in data.materials:
        material_product = db.query(Product).filter(Product.id == material.product_id).first()

        if not material_product:
            raise HTTPException(
                status_code=404,
                detail=f"Material product not found: {material.product_id}"
            )

        material_inventory = (
            db.query(Inventory)
            .filter(
                Inventory.product_id == material.product_id,
                Inventory.warehouse_id == data.warehouse_id,
            )
            .first()
        )

        if not material_inventory:
            raise HTTPException(
                status_code=400,
                detail=f"No inventory found for material {material.product_id}"
            )

        if material_inventory.current_stock < material.quantity_used:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough stock for material {material.product_id}. Available: {material_inventory.current_stock}"
            )

        batch = ProductionBatch(
        batch_code=data.batch_code,
        output_product_id=data.output_product_id,
        warehouse_id=data.warehouse_id,
        output_quantity=data.output_quantity,

        manufactured_date=data.manufactured_date,
        expiry_date=data.expiry_date,

        supervisor_name=data.supervisor_name,
        note=data.note,

        status="completed",
        batch_status="ACTIVE"
        )

    db.add(batch)
    db.flush()

    for material in data.materials:
        material_inventory = (
            db.query(Inventory)
            .filter(
                Inventory.product_id == material.product_id,
                Inventory.warehouse_id == data.warehouse_id,
            )
            .first()
        )

        material_inventory.current_stock -= material.quantity_used

        batch_material = ProductionBatchMaterial(
            batch_id=batch.id,
            product_id=material.product_id,
            quantity_used=material.quantity_used
        )

        consumption_movement = InventoryMovement(
            product_id=material.product_id,
            warehouse_id=data.warehouse_id,
            change_quantity=-material.quantity_used,
            movement_type="PRODUCTION_CONSUMPTION",
            reference_type="PRODUCTION_BATCH",
            reference_id=str(batch.id),
            note=f"Material consumed for batch {batch.batch_code}"
        )

        db.add(batch_material)
        db.add(consumption_movement)

    output_inventory = (
        db.query(Inventory)
        .filter(
            Inventory.product_id == data.output_product_id,
            Inventory.warehouse_id == data.warehouse_id,
        )
        .first()
    )

    if not output_inventory:
        output_inventory = Inventory(
            product_id=data.output_product_id,
            warehouse_id=data.warehouse_id,
            current_stock=0
        )
        db.add(output_inventory)
        db.flush()

    output_inventory.current_stock += data.output_quantity
    inventory_batch = InventoryBatch(
    production_batch_id=batch.id,
    product_id=data.output_product_id,
    warehouse_id=data.warehouse_id,
    batch_code=data.batch_code,
    available_quantity=data.output_quantity,
    manufactured_date=data.manufactured_date,
    expiry_date=data.expiry_date,
    status="ACTIVE"
    )

    db.add(inventory_batch)

    output_movement = InventoryMovement(
        product_id=data.output_product_id,
        warehouse_id=data.warehouse_id,
        change_quantity=data.output_quantity,
        movement_type="PRODUCTION_OUTPUT",
        reference_type="PRODUCTION_BATCH",
        reference_id=str(batch.id),
        note=f"Finished goods produced from batch {batch.batch_code}"
    )

    db.add(output_movement)

    db.commit()
    db.refresh(batch)

    return batch


@router.get("/batches", response_model=list[ProductionBatchResponse])
def get_production_batches(db: Session = Depends(get_db)):
    return db.query(ProductionBatch).order_by(ProductionBatch.created_at.desc()).all()