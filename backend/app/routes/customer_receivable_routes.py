from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.customer_ledger import CustomerLedger
from app.models.customer_payment import CustomerPayment
from app.models.retailer import Retailer
from app.schemas.customer_receivable_schema import (
    CustomerLedgerResponse,
    CustomerOutstandingResponse,
    CustomerPaymentCreate,
    CustomerPaymentPostingResponse,
    CustomerPaymentResponse,
)
from app.services.finance.receivables_service import (
    ReceivablesService,
)


router = APIRouter(
    prefix="/finance/receivables",
    tags=["Finance - Receivables"],
)


@router.post(
    "/payments",
    response_model=CustomerPaymentPostingResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_customer_payment(
    payload: CustomerPaymentCreate,
    db: Session = Depends(get_db),
):
    (
        payment,
        ledger_entry,
        outstanding_balance,
        order_payment_status,
    ) = ReceivablesService.record_payment(
        db=db,
        payload=payload,
    )

    return {
        "payment": payment,
        "ledger_entry": ledger_entry,
        "outstanding_balance": outstanding_balance,
        "order_payment_status": order_payment_status,
    }


@router.get(
    "/retailers/{retailer_id}/outstanding",
    response_model=CustomerOutstandingResponse,
)
def get_retailer_outstanding(
    retailer_id: UUID,
    db: Session = Depends(get_db),
):
    retailer = (
        db.query(Retailer)
        .filter(Retailer.id == retailer_id)
        .first()
    )

    if retailer is None:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Retailer not found",
        )

    return {
        "retailer_id": retailer.id,
        "business_name": retailer.business_name,
        "outstanding_balance": (
            ReceivablesService.get_retailer_outstanding(
                db=db,
                retailer_id=retailer.id,
            )
        ),
    }


@router.get(
    "/retailers/{retailer_id}/ledger",
    response_model=list[CustomerLedgerResponse],
)
def get_retailer_ledger(
    retailer_id: UUID,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return (
        db.query(CustomerLedger)
        .filter(
            CustomerLedger.retailer_id == retailer_id
        )
        .order_by(CustomerLedger.created_at.desc())
        .limit(limit)
        .all()
    )


@router.get(
    "/retailers/{retailer_id}/payments",
    response_model=list[CustomerPaymentResponse],
)
def get_retailer_payments(
    retailer_id: UUID,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return (
        db.query(CustomerPayment)
        .filter(
            CustomerPayment.retailer_id == retailer_id
        )
        .order_by(CustomerPayment.received_at.desc())
        .limit(limit)
        .all()
    )


@router.get(
    "/orders/{order_id}/ledger",
    response_model=list[CustomerLedgerResponse],
)
def get_order_ledger(
    order_id: UUID,
    db: Session = Depends(get_db),
):
    return (
        db.query(CustomerLedger)
        .filter(CustomerLedger.order_id == order_id)
        .order_by(CustomerLedger.created_at.asc())
        .all()
    )