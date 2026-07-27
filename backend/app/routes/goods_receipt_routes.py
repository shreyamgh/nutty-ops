from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    status,
)
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.schemas.goods_receipt_schema import (
    GoodsReceiptCreate,
    GoodsReceiptResponse,
)
from app.services.goods_receipt_service import (
    GoodsReceiptService,
)


router = APIRouter(
    prefix="/goods-receipts",
    tags=["Goods Receipts"],
)


@router.post(
    "/",
    response_model=GoodsReceiptResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_goods_receipt(
    payload: GoodsReceiptCreate,
    db: Session = Depends(get_db),
):
    return GoodsReceiptService.create_goods_receipt(
        db=db,
        payload=payload,
    )


@router.get(
    "/",
    response_model=list[GoodsReceiptResponse],
)
def get_goods_receipts(
    purchase_order_id: UUID | None = None,
    supplier_id: UUID | None = None,
    warehouse_id: UUID | None = None,
    grn_number: str | None = None,
    db: Session = Depends(get_db),
):
    return GoodsReceiptService.get_goods_receipts(
        db=db,
        purchase_order_id=purchase_order_id,
        supplier_id=supplier_id,
        warehouse_id=warehouse_id,
        grn_number=grn_number,
    )


@router.get(
    "/{goods_receipt_id}",
    response_model=GoodsReceiptResponse,
)
def get_goods_receipt(
    goods_receipt_id: UUID,
    db: Session = Depends(get_db),
):
    return GoodsReceiptService.get_goods_receipt(
        db=db,
        goods_receipt_id=goods_receipt_id,
    )