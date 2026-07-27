from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import SessionLocal
from app.models.production_batch import ProductionBatch
from app.schemas.production_schema import (
    ProductionBatchCreate,
    ProductionBatchResponse,
)
from app.services.production_service import ProductionService


router = APIRouter(
    prefix="/production",
    tags=["Production"],
)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


@router.post(
    "/batches",
    response_model=ProductionBatchResponse,
)
def create_production_batch(
    data: ProductionBatchCreate,
    db: Session = Depends(get_db),
):
    return ProductionService.execute_production(
        db=db,
        payload=data,
    )


@router.get(
    "/batches",
    response_model=list[ProductionBatchResponse],
)
def get_production_batches(
    db: Session = Depends(get_db),
):
    return (
        db.query(ProductionBatch)
        .order_by(
            ProductionBatch.created_at.desc()
        )
        .all()
    )