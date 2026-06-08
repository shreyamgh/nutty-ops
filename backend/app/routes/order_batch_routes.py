from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import SessionLocal
from app.models.order_batch_allocation import OrderBatchAllocation
from app.schemas.order_batch_allocation_schema import (
    OrderBatchAllocationResponse
)

router = APIRouter(
    prefix="/order-batch-allocations",
    tags=["Order Batch Allocations"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=list[OrderBatchAllocationResponse])
def get_allocations(db: Session = Depends(get_db)):
    return db.query(OrderBatchAllocation).all()