from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.schemas.shg_schema import (
    SHGGroupCreate,
    SHGGroupDetailResponse,
    SHGGroupResponse,
    SHGJobWorkCreate,
    SHGJobWorkResponse,
    SHGPaymentCreate,
    SHGPaymentResponse,
)
from app.services.shg_service import SHGService

router = APIRouter(
    prefix="/shg",
    tags=["Women SHG Labor & Job-Work"],
)


@router.post(
    "/groups",
    response_model=SHGGroupResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register Women SHG Partner Group",
)
def create_shg_group(
    payload: SHGGroupCreate,
    db: Session = Depends(get_db),
):
    return SHGService.create_shg_group(db=db, payload=payload)


@router.get(
    "/groups",
    response_model=list[SHGGroupResponse],
    summary="List All Partner SHG Groups",
)
def get_shg_groups(
    db: Session = Depends(get_db),
):
    return SHGService.get_shg_groups(db=db)


@router.get(
    "/groups/{shg_id}",
    response_model=SHGGroupDetailResponse,
    summary="Get SHG Group Details, Work History & Wages",
)
def get_shg_detail(
    shg_id: UUID,
    db: Session = Depends(get_db),
):
    return SHGService.get_shg_detail(db=db, shg_id=shg_id)


@router.post(
    "/job-works",
    response_model=SHGJobWorkResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record Batch Processing Job-Work (Capitalize Direct Labor)",
)
def record_job_work(
    payload: SHGJobWorkCreate,
    db: Session = Depends(get_db),
):
    return SHGService.record_job_work(db=db, payload=payload)


@router.post(
    "/payments",
    response_model=SHGPaymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Disburse Wage Payment to SHG Group",
)
def record_payment(
    payload: SHGPaymentCreate,
    db: Session = Depends(get_db),
):
    return SHGService.record_payment(db=db, payload=payload)
