from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.schemas.farmer_schema import (
    FarmerCreate,
    FarmerPassbookResponse,
    FarmerPaymentCreate,
    FarmerPaymentResponse,
    FarmerProcurementCreate,
    FarmerProcurementResponse,
    FarmerResponse,
)
from app.services.farmer_service import FarmerService

router = APIRouter(
    prefix="/farmers",
    tags=["Farmer Direct Procurement"],
)


@router.post(
    "/",
    response_model=FarmerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register Farmer",
)
def create_farmer(
    payload: FarmerCreate,
    db: Session = Depends(get_db),
):
    return FarmerService.create_farmer(db=db, payload=payload)


@router.get(
    "/",
    response_model=list[FarmerResponse],
    summary="List Farmers",
)
def get_farmers(
    village: Optional[str] = Query(None, description="Filter by village"),
    db: Session = Depends(get_db),
):
    return FarmerService.get_farmers(db=db, village=village)


@router.get(
    "/{farmer_id}/passbook",
    response_model=FarmerPassbookResponse,
    summary="Get Farmer Passbook & Harvest Ledger",
)
def get_farmer_passbook(
    farmer_id: UUID,
    db: Session = Depends(get_db),
):
    return FarmerService.get_farmer_passbook(db=db, farmer_id=farmer_id)


@router.post(
    "/procurements",
    response_model=FarmerProcurementResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record Farmgate Procurement & Inward Raw Stock",
)
def record_procurement(
    payload: FarmerProcurementCreate,
    db: Session = Depends(get_db),
):
    return FarmerService.record_procurement(db=db, payload=payload)


@router.post(
    "/payments",
    response_model=FarmerPaymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Disburse Direct Payment to Farmer",
)
def record_payment(
    payload: FarmerPaymentCreate,
    db: Session = Depends(get_db),
):
    return FarmerService.record_payment(db=db, payload=payload)
