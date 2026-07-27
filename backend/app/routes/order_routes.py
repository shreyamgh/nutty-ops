from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    status,
)

from app.schemas.order_schema import (
    OrderCreate,
    OrderDispatchRequest,
    OrderResponse,
)

from sqlalchemy.orm import Session


from app.database.db import get_db
from app.schemas.order_schema import (
    OrderCreate,
    OrderResponse,
)
from app.services.order_service import OrderService


router = APIRouter(
    prefix="/orders",
    tags=["Sales Orders"],
)

@router.put(
    "/{order_id}/dispatch",
    response_model=OrderResponse,
)
def dispatch_order(
    order_id: UUID,
    payload: OrderDispatchRequest,
    db: Session = Depends(get_db),
):
    return OrderService.dispatch_order(
        db=db,
        order_id=order_id,
        payload=payload,
    )

@router.post(
    "/",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
):
    return OrderService.create_order(
        db=db,
        payload=payload,
    )




@router.get(
    "/",
    response_model=list[OrderResponse],
)
def get_orders(
    retailer_id: UUID | None = None,
    warehouse_id: UUID | None = None,
    order_status: str | None = None,
    payment_status: str | None = None,
    order_number: str | None = None,
    db: Session = Depends(get_db),
):
    return OrderService.get_orders(
        db=db,
        retailer_id=retailer_id,
        warehouse_id=warehouse_id,
        order_status=order_status,
        payment_status=payment_status,
        order_number=order_number,
    )


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
)
def get_order(
    order_id: UUID,
    db: Session = Depends(get_db),
):
    return OrderService.get_order(
        db=db,
        order_id=order_id,
    )


@router.put(
    "/{order_id}/approve",
    response_model=OrderResponse,
)
def approve_order(
    order_id: UUID,
    db: Session = Depends(get_db),
):
    return OrderService.approve_order(
        db=db,
        order_id=order_id,
    )

@router.put(
    "/{order_id}/reserve",
    response_model=OrderResponse,
)
def reserve_order(
    order_id: UUID,
    db: Session = Depends(get_db),
):
    return OrderService.reserve_order(
        db=db,
        order_id=order_id,
    )


@router.put(
    "/{order_id}/release-reservation",
    response_model=OrderResponse,
)
def release_reservation(
    order_id: UUID,
    db: Session = Depends(get_db),
):
    return OrderService.release_reservation(
        db=db,
        order_id=order_id,
    )


@router.put(
    "/{order_id}/cancel",
    response_model=OrderResponse,
)
def cancel_order(
    order_id: UUID,
    db: Session = Depends(get_db),
):
    return OrderService.cancel_order(
        db=db,
        order_id=order_id,
    )