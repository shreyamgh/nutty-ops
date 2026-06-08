from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import date

from app.database.db import SessionLocal
from app.models.inventory_batch import InventoryBatch
from app.schemas.inventory_batch_schema import InventoryBatchResponse

router = APIRouter(prefix="/inventory-batches", tags=["Inventory Batches"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=list[InventoryBatchResponse])
def get_inventory_batches(db: Session = Depends(get_db)):
    return db.query(InventoryBatch).order_by(InventoryBatch.expiry_date.asc()).all()


@router.get("/expiring-soon", response_model=list[InventoryBatchResponse])
def get_expiring_soon_batches(db: Session = Depends(get_db)):
    today = date.today()

    return (
        db.query(InventoryBatch)
        .filter(
            InventoryBatch.expiry_date >= today,
            InventoryBatch.status == "ACTIVE",
        )
        .order_by(InventoryBatch.expiry_date.asc())
        .limit(20)
        .all()
    )