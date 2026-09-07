from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.supplier import Supplier
from app.models.supplier_ledger import SupplierLedger
from app.models.supplier_payment import SupplierPayment
from app.schemas.supplier_payable_schema import (
    SupplierLedgerResponse,
    SupplierOutstandingResponse,
    SupplierPaymentCreate,
    SupplierPaymentPostingResponse,
    SupplierPaymentResponse,
)
from app.services.finance.payables_service import (
    PayablesService,
)


router = APIRouter(
    prefix="/finance/payables",
    tags=["Finance - Payables"],
)


@router.post(
    "/payments",
    response_model=SupplierPaymentPostingResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_supplier_payment(
    payload: SupplierPaymentCreate,
    db: Session = Depends(get_db),
):
    (
        payment,
        ledger_entry,
        outstanding_balance,
    ) = PayablesService.record_payment(
        db=db,
        payload=payload,
    )

    return {
        "payment": payment,
        "ledger_entry": ledger_entry,
        "outstanding_balance": outstanding_balance,
    }


@router.get(
    "/suppliers/{supplier_id}/outstanding",
    response_model=SupplierOutstandingResponse,
)
def get_supplier_outstanding(
    supplier_id: UUID,
    db: Session = Depends(get_db),
):
    supplier = (
        db.query(Supplier)
        .filter(Supplier.id == supplier_id)
        .first()
    )

    if supplier is None:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found",
        )

    return {
        "supplier_id": supplier.id,
        "business_name": supplier.business_name,
        "outstanding_balance": (
            PayablesService.get_supplier_outstanding(
                db=db,
                supplier_id=supplier.id,
            )
        ),
    }


@router.get(
    "/suppliers/{supplier_id}/ledger",
    response_model=list[SupplierLedgerResponse],
)
def get_supplier_ledger(
    supplier_id: UUID,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return (
        db.query(SupplierLedger)
        .filter(
            SupplierLedger.supplier_id == supplier_id
        )
        .order_by(SupplierLedger.created_at.desc())
        .limit(limit)
        .all()
    )


@router.get(
    "/suppliers/{supplier_id}/payments",
    response_model=list[SupplierPaymentResponse],
)
def get_supplier_payments(
    supplier_id: UUID,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return (
        db.query(SupplierPayment)
        .filter(
            SupplierPayment.supplier_id == supplier_id
        )
        .order_by(
            SupplierPayment.payment_date.desc()
        )
        .limit(limit)
        .all()
    )