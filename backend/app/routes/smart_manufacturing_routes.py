from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.schemas.smart_manufacturing_schema import (
    ProductionPlanRequest,
    ProductionPlanResponse,
)
from app.services.smart_manufacturing_service import (
    SmartManufacturingService,
)

router = APIRouter(
    prefix="/smart-manufacturing",
    tags=["Smart Manufacturing"],
)


@router.post(
    "/plan",
    response_model=ProductionPlanResponse,
)
def create_production_plan(
    payload: ProductionPlanRequest,
    db: Session = Depends(get_db),
):
    return SmartManufacturingService.create_production_plan(
        db=db,
        payload=payload,
    )