from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.schemas.quality_schema import (
    BatchQualityLabRecordCreate,
    BatchQualityLabRecordResponse,
    PublicTraceabilityResponse,
)
from app.services.quality_service import QualityService

router = APIRouter(
    prefix="/quality",
    tags=["Quality & Clean-Label Traceability"],
)


@router.post(
    "/lab-records",
    response_model=BatchQualityLabRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record CSIR-NABL Lab Test Report for Batch",
)
def record_lab_certificate(
    payload: BatchQualityLabRecordCreate,
    db: Session = Depends(get_db),
):
    return QualityService.record_lab_certificate(db=db, payload=payload)


@router.get(
    "/trace/{batch_code}",
    response_model=PublicTraceabilityResponse,
    summary="Public Farm-to-Jar Traceability Endpoint (Consumer QR Target)",
)
def get_public_trace(
    batch_code: str,
    db: Session = Depends(get_db),
):
    return QualityService.get_public_trace(db=db, batch_code=batch_code)
