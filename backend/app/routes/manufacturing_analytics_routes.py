from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date

from app.database.db import SessionLocal

from app.models.production_batch import ProductionBatch
from app.models.production_batch_material import ProductionBatchMaterial
from app.models.inventory_batch import InventoryBatch

router = APIRouter(
    prefix="/manufacturing-analytics",
    tags=["Manufacturing Analytics"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/summary")
def get_manufacturing_summary(db: Session = Depends(get_db)):
    total_batches = db.query(ProductionBatch).count()

    total_output = (
        db.query(func.coalesce(func.sum(ProductionBatch.output_quantity), 0))
        .scalar()
    )

    total_material_consumed = (
        db.query(func.coalesce(func.sum(ProductionBatchMaterial.quantity_used), 0))
        .scalar()
    )

    active_batches = (
        db.query(InventoryBatch)
        .filter(InventoryBatch.status == "ACTIVE")
        .count()
    )

    today = date.today()

    expired_batches = (
        db.query(InventoryBatch)
        .filter(
            InventoryBatch.expiry_date < today,
            InventoryBatch.status == "ACTIVE"
        )
        .count()
    )

    return {
        "total_batches": total_batches,
        "total_output": total_output,
        "total_material_consumed": total_material_consumed,
        "active_batches": active_batches,
        "expired_batches": expired_batches
    }


@router.get("/today")
def get_today_manufacturing(db: Session = Depends(get_db)):
    today = date.today()

    batches_today = (
        db.query(ProductionBatch)
        .filter(ProductionBatch.manufactured_date == today)
        .all()
    )

    output_today = sum(batch.output_quantity for batch in batches_today)

    batch_ids = [batch.id for batch in batches_today]

    materials_consumed_today = 0

    if batch_ids:
        materials_consumed_today = (
            db.query(func.coalesce(func.sum(ProductionBatchMaterial.quantity_used), 0))
            .filter(ProductionBatchMaterial.batch_id.in_(batch_ids))
            .scalar()
        )

    return {
        "date": today,
        "batches_today": len(batches_today),
        "output_today": output_today,
        "materials_consumed_today": materials_consumed_today
    }


@router.get("/expiry-alerts")
def get_expiry_alerts(db: Session = Depends(get_db)):
    today = date.today()

    batches = (
        db.query(InventoryBatch)
        .filter(
            InventoryBatch.expiry_date >= today,
            InventoryBatch.status == "ACTIVE",
            InventoryBatch.available_quantity > 0,
        )
        .order_by(InventoryBatch.expiry_date.asc())
        .all()
    )

    return [
        {
            "batch_id": batch.id,
            "batch_code": batch.batch_code,
            "product_id": batch.product_id,
            "warehouse_id": batch.warehouse_id,
            "available_quantity": batch.available_quantity,
            "manufactured_date": batch.manufactured_date,
            "expiry_date": batch.expiry_date,
            "status": batch.status
        }
        for batch in batches
    ]        