from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.schemas.bom_schema import (
    BOMCreate,
    BOMResponse,
    MaterialRequirementResponse,
)
from app.services.bom_service import BOMService

router = APIRouter(
    prefix="/boms",
    tags=["Bill of Materials"],
)


@router.post(
    "/",
    response_model=BOMResponse,
)
def create_bom(
    payload: BOMCreate,
    db: Session = Depends(get_db),
):
    return BOMService.create_bom(
        db=db,
        payload=payload,
    )


@router.get(
    "/",
    response_model=list[BOMResponse],
)
def get_boms(
    db: Session = Depends(get_db),
):
    return BOMService.get_boms(db)


@router.get(
    "/{bom_id}",
    response_model=BOMResponse,
)
def get_bom(
    bom_id: UUID,
    db: Session = Depends(get_db),
):
    return BOMService.get_bom(
        db=db,
        bom_id=bom_id,
    )


@router.put(
    "/{bom_id}/status",
    response_model=BOMResponse,
)
def update_bom_status(
    bom_id: UUID,
    is_active: bool,
    db: Session = Depends(get_db),
):
    return BOMService.update_bom_status(
        db=db,
        bom_id=bom_id,
        is_active=is_active,
    )


@router.get(
    "/{bom_id}/requirements",
    response_model=list[MaterialRequirementResponse],
)
def calculate_material_requirements(
    bom_id: UUID,
    planned_output_quantity: Decimal = Query(gt=0),
    db: Session = Depends(get_db),
):
    return BOMService.calculate_material_requirements(
        db=db,
        bom_id=bom_id,
        planned_output_quantity=planned_output_quantity,
    )


@router.delete("/{bom_id}")
def delete_bom(
    bom_id: UUID,
    db: Session = Depends(get_db),
):
    return BOMService.delete_bom(
        db=db,
        bom_id=bom_id,
    )