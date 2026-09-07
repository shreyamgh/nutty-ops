from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants.journal_sources import (
    JournalSourceType,
)
from app.core.constants.payables import (
    SupplierLedgerEntryType,
)
from app.core.constants.posting_accounts import (
    PostingAccounts,
)
from app.models.supplier import Supplier
from app.models.supplier_ledger import SupplierLedger
from app.models.supplier_payment import SupplierPayment
from app.schemas.journal_schema import (
    JournalEntryCreate,
    JournalLineCreate,
)
from app.schemas.supplier_payable_schema import (
    SupplierPaymentCreate,
)
from app.services.finance.journal_posting_service import (
    JournalPostingService,
)


MONEY_PRECISION = Decimal("0.01")


def money(value) -> Decimal:
    return Decimal(str(value)).quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


class PayablesService:
    @staticmethod
    def get_supplier_outstanding(
        db: Session,
        supplier_id: UUID,
    ) -> Decimal:
        supplier = (
            db.query(Supplier)
            .filter(Supplier.id == supplier_id)
            .first()
        )

        if supplier is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Supplier not found",
            )

        return money(
            supplier.outstanding_balance or 0
        )

    @staticmethod
    def record_payment(
        db: Session,
        payload: SupplierPaymentCreate,
    ) -> tuple[
        SupplierPayment,
        SupplierLedger,
        Decimal,
    ]:
        """
        Record a supplier payment atomically.

        Creates a supplier payment, reduces supplier outstanding,
        posts a signed PAYMENT entry to the supplier ledger, and
        creates the double-entry journal entry in the General Ledger.
        """

        payment_amount = money(payload.amount)

        if payment_amount <= Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Payment amount must be greater than zero",
            )

        try:
            supplier = (
                db.query(Supplier)
                .filter(
                    Supplier.id == payload.supplier_id
                )
                .with_for_update()
                .first()
            )

            if supplier is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Supplier not found",
                )

            current_balance = money(
                supplier.outstanding_balance or 0
            )

            if current_balance <= Decimal("0.00"):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "The supplier has no outstanding balance"
                    ),
                )

            if payment_amount > current_balance:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "Payment amount cannot exceed the supplier's "
                        f"outstanding balance of ₹{current_balance}"
                    ),
                )

            new_balance = money(
                current_balance - payment_amount
            )

            payment = SupplierPayment(
                supplier_id=supplier.id,
                payment_date=payload.payment_date,
                amount=payment_amount,
                payment_method=payload.payment_method,
                reference_number=payload.reference_number,
                remarks=payload.remarks,
            )

            db.add(payment)
            db.flush()

            ledger_entry = SupplierLedger(
                supplier_id=supplier.id,
                payment_id=payment.id,
                entry_type=(
                    SupplierLedgerEntryType.PAYMENT
                ),
                amount=-payment_amount,
                balance_after=new_balance,
                remarks=(
                    payload.remarks
                    or "Payment made to supplier"
                ),
            )

            supplier.outstanding_balance = new_balance

            db.add(ledger_entry)
            db.flush()

            # Post to General Ledger: Dr 2000 Accounts Payable / Cr 1010 Bank
            posting_service = JournalPostingService(db)
            posting_service.post(
                JournalEntryCreate(
                    entry_date=payload.payment_date,
                    source_type=JournalSourceType.SUPPLIER_PAYMENT,
                    source_id=payment.id,
                    description=(
                        f"Supplier payment "
                        f"{payment.reference_number or payment.id}"
                    ),
                    lines=[
                        JournalLineCreate(
                            account_code=PostingAccounts.ACCOUNTS_PAYABLE,
                            debit_amount=payment_amount,
                            credit_amount=Decimal("0.00"),
                            narration=f"Payment to {supplier.business_name}",
                        ),
                        JournalLineCreate(
                            account_code=PostingAccounts.BANK,
                            debit_amount=Decimal("0.00"),
                            credit_amount=payment_amount,
                            narration=(
                                f"Bank disbursement "
                                f"({payload.payment_method})"
                            ),
                        ),
                    ],
                )
            )

            db.commit()

            db.refresh(payment)
            db.refresh(ledger_entry)

            return (
                payment,
                ledger_entry,
                new_balance,
            )

        except HTTPException:
            db.rollback()
            raise

        except IntegrityError as exc:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "The supplier payment could not be posted "
                    "because it conflicts with an existing "
                    "financial record"
                ),
            ) from exc

        except Exception:
            db.rollback()
            raise