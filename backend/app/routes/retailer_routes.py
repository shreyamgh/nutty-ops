from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.schemas.retailer_schema import (
    RetailerCreate,
    RetailerResponse,
    RetailerUpdate,
)
from app.services.retailer_service import RetailerService


router = APIRouter(
    prefix="/retailers",
    tags=["Retailers"],
)


@router.post(
    "/",
    response_model=RetailerResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_retailer(
    payload: RetailerCreate,
    db: Session = Depends(get_db),
):
    return RetailerService.create_retailer(
        db=db,
        payload=payload,
    )


@router.get(
    "/",
    response_model=list[RetailerResponse],
)
def get_retailers(
    business_name: str | None = None,
    phone: str | None = None,
    city: str | None = None,
    db: Session = Depends(get_db),
):
    return RetailerService.get_retailers(
        db=db,
        business_name=business_name,
        phone=phone,
        city=city,
    )


@router.get(
    "/{retailer_id}",
    response_model=RetailerResponse,
)
def get_retailer(
    retailer_id: UUID,
    db: Session = Depends(get_db),
):
    return RetailerService.get_retailer_or_404(
        db=db,
        retailer_id=retailer_id,
    )


@router.patch(
    "/{retailer_id}",
    response_model=RetailerResponse,
)
def update_retailer(
    retailer_id: UUID,
    payload: RetailerUpdate,
    db: Session = Depends(get_db),
):
    return RetailerService.update_retailer(
        db=db,
        retailer_id=retailer_id,
        payload=payload,
    )


@router.delete(
    "/{retailer_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_retailer(
    retailer_id: UUID,
    db: Session = Depends(get_db),
):
    RetailerService.delete_retailer(
        db=db,
        retailer_id=retailer_id,
    )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )