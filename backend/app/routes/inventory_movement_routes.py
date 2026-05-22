from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import SessionLocal
from app.models.inventory_movement import InventoryMovement
from app.schemas.inventory_movement_schema import InventoryMovementResponse

router = APIRouter(prefix="/inventory-movements", tags=["Inventory Movements"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=list[InventoryMovementResponse])
def get_inventory_movements(db: Session = Depends(get_db)):
    return db.query(InventoryMovement).order_by(InventoryMovement.created_at.desc()).all()


@router.get("/product/{product_id}", response_model=list[InventoryMovementResponse])
def get_product_inventory_movements(product_id: UUID, db: Session = Depends(get_db)):
    return (
        db.query(InventoryMovement)
        .filter(InventoryMovement.product_id == product_id)
        .order_by(InventoryMovement.created_at.desc())
        .all()
    )