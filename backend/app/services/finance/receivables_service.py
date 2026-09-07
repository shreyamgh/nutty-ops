from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants.finance import CustomerLedgerEntryType
from app.core.constants.journal_sources import JournalSourceType
from app.core.constants.payment_status import PaymentStatus
from app.core.constants.posting_accounts import PostingAccounts
from app.models.customer_ledger import CustomerLedger
from app.models.customer_payment import CustomerPayment
from app.models.order import Order
from app.models.retailer import Retailer
from app.schemas.customer_receivable_schema import (
    CustomerPaymentCreate,
)
from app.schemas.journal_schema import (
    JournalEntryCreate,
    JournalLineCreate,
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


class ReceivablesService:
    @staticmethod
    def record_sale(
        db: Session,
        order: Order,
    ) -> CustomerLedger:
        """
        Post a completed sales order to customer receivables.

        This method does not commit. The calling service owns the
        surrounding transaction.
        """

        if order.retailer_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Sales order does not have a retailer",
            )

        sale_amount = money(order.total_amount or 0)

        if sale_amount <= Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Sales order total must be greater than zero "
                    "before receivables can be posted"
                ),
            )

        retailer = (
            db.query(Retailer)
            .filter(Retailer.id == order.retailer_id)
            .with_for_update()
            .first()
        )

        if retailer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    "Retailer linked to sales order was not found"
                ),
            )

        existing_entry = (
            db.query(CustomerLedger)
            .filter(
                CustomerLedger.order_id == order.id,
                CustomerLedger.entry_type
                == CustomerLedgerEntryType.SALE,
            )
            .first()
        )

        posting_service = JournalPostingService(db)

        # Resolve transaction date from order timestamp or fallback to current UTC date
        sale_date = (
            order.created_at.date()
            if getattr(order, "created_at", None) is not None
            else datetime.now(timezone.utc).date()
        )

        narration_text = (
            f"Receivable from {retailer.business_name}"
            if retailer.business_name
            else f"Receivable for order {order.order_number}"
        )

        if existing_entry is not None:
            # Subledger entry already exists; ensure the GL entry is also posted
            existing_journal = posting_service._find_existing_source_entry(
                source_type=JournalSourceType.SALES_ORDER,
                source_id=order.id,
            )
            if existing_journal is None:
                posting_service.post(
                    JournalEntryCreate(
                        entry_date=sale_date,
                        source_type=JournalSourceType.SALES_ORDER,
                        source_id=order.id,
                        description=f"Sales recognition for order {order.order_number}",
                        lines=[
                            JournalLineCreate(
                                account_code=PostingAccounts.ACCOUNTS_RECEIVABLE,
                                debit_amount=sale_amount,
                                credit_amount=Decimal("0.00"),
                                narration=narration_text,
                            ),
                            JournalLineCreate(
                                account_code=PostingAccounts.SALES_REVENUE,
                                debit_amount=Decimal("0.00"),
                                credit_amount=sale_amount,
                                narration=f"Sales revenue for order {order.order_number}",
                            ),
                        ],
                    )
                )
            return existing_entry

        current_balance = money(
            retailer.outstanding_balance or 0
        )

        new_balance = money(
            current_balance + sale_amount
        )

        ledger_entry = CustomerLedger(
            retailer_id=retailer.id,
            order_id=order.id,
            entry_type=CustomerLedgerEntryType.SALE,
            amount=sale_amount,
            balance_after=new_balance,
            remarks=(
                f"Receivable created for sales order "
                f"{order.order_number}"
            ),
        )

        retailer.outstanding_balance = new_balance

        db.add(ledger_entry)
        db.flush()

        # Post to General Ledger: Dr 1100 Accounts Receivable / Cr 4000 Sales Revenue
        posting_service.post(
            JournalEntryCreate(
                entry_date=sale_date,
                source_type=JournalSourceType.SALES_ORDER,
                source_id=order.id,
                description=f"Sales recognition for order {order.order_number}",
                lines=[
                    JournalLineCreate(
                        account_code=PostingAccounts.ACCOUNTS_RECEIVABLE,
                        debit_amount=sale_amount,
                        credit_amount=Decimal("0.00"),
                        narration=narration_text,
                    ),
                    JournalLineCreate(
                        account_code=PostingAccounts.SALES_REVENUE,
                        debit_amount=Decimal("0.00"),
                        credit_amount=sale_amount,
                        narration=f"Sales revenue for order {order.order_number}",
                    ),
                ],
            )
        )

        return ledger_entry

    @staticmethod
    def get_retailer_outstanding(
        db: Session,
        retailer_id: UUID,
    ) -> Decimal:
        retailer = (
            db.query(Retailer)
            .filter(Retailer.id == retailer_id)
            .first()
        )

        if retailer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Retailer not found",
            )

        return money(
            retailer.outstanding_balance or 0
        )

    @staticmethod
    def get_order_outstanding(
        db: Session,
        order_id: UUID,
    ) -> Decimal:
        ledger_total = (
            db.query(
                func.coalesce(
                    func.sum(CustomerLedger.amount),
                    0,
                )
            )
            .filter(
                CustomerLedger.order_id == order_id,
            )
            .scalar()
        )

        return money(ledger_total or 0)

    @staticmethod
    def record_payment(
        db: Session,
        payload: CustomerPaymentCreate,
    ) -> tuple[
        CustomerPayment,
        CustomerLedger,
        Decimal,
        str | None,
    ]:
        """
        Record a customer payment atomically.

        The operation creates a payment record, creates a signed
        ledger entry, reduces retailer outstanding, updates the
        linked order payment status, and posts the accounting entry.
        """

        payment_amount = money(payload.amount)

        if payment_amount <= Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Payment amount must be greater than zero",
            )

        order = None

        try:
            if payload.order_id is not None:
                order = (
                    db.query(Order)
                    .filter(Order.id == payload.order_id)
                    .with_for_update()
                    .first()
                )

                if order is None:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Sales order not found",
                    )

                if order.retailer_id != payload.retailer_id:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=(
                            "The sales order does not belong to "
                            "the supplied retailer"
                        ),
                    )

            retailer = (
                db.query(Retailer)
                .filter(
                    Retailer.id == payload.retailer_id
                )
                .with_for_update()
                .first()
            )

            if retailer is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Retailer not found",
                )

            current_balance = money(
                retailer.outstanding_balance or 0
            )

            if current_balance <= Decimal("0.00"):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "The retailer has no outstanding balance"
                    ),
                )

            if payment_amount > current_balance:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "Payment amount cannot exceed the retailer's "
                        f"outstanding balance of ₹{current_balance}"
                    ),
                )

            order_outstanding = None

            if order is not None:
                order_outstanding = (
                    ReceivablesService.get_order_outstanding(
                        db=db,
                        order_id=order.id,
                    )
                )

                if order_outstanding <= Decimal("0.00"):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=(
                            "The sales order has no outstanding "
                            "receivable"
                        ),
                    )

                if payment_amount > order_outstanding:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            "Payment amount cannot exceed the order's "
                            f"outstanding amount of ₹{order_outstanding}"
                        ),
                    )

            new_balance = money(
                current_balance - payment_amount
            )

            payment = CustomerPayment(
                retailer_id=retailer.id,
                order_id=(
                    order.id
                    if order is not None
                    else None
                ),
                payment_method=payload.payment_method,
                reference_number=payload.reference_number,
                amount=payment_amount,
                received_by=payload.received_by,
                remarks=payload.remarks,
            )

            db.add(payment)
            db.flush()

            # Resolve the payment timestamp for the journal entry
            # date. received_at is populated by a database
            # server_default, so the ORM instance may not hold the
            # value until it is refreshed; fall back to the current
            # UTC time if it is still unavailable.
            received_at = payment.received_at

            if received_at is None:
                db.refresh(
                    payment,
                    attribute_names=["received_at"],
                )
                received_at = payment.received_at

            if received_at is None:
                received_at = datetime.now(timezone.utc)

            entry_date = received_at.date()

            ledger_entry = CustomerLedger(
                retailer_id=retailer.id,
                order_id=(
                    order.id
                    if order is not None
                    else None
                ),
                payment_id=payment.id,
                entry_type=CustomerLedgerEntryType.PAYMENT,
                amount=-payment_amount,
                balance_after=new_balance,
                remarks=(
                    payload.remarks
                    or (
                        "Payment received"
                        + (
                            f" against sales order "
                            f"{order.order_number}"
                            if order is not None
                            else ""
                        )
                    )
                ),
            )

            retailer.outstanding_balance = new_balance

            db.add(ledger_entry)
            db.flush()

            order_payment_status = None

            if order is not None:
                remaining_order_balance = money(
                    order_outstanding - payment_amount
                )

                if remaining_order_balance == Decimal("0.00"):
                    order.payment_status = PaymentStatus.PAID
                else:
                    order.payment_status = (
                        PaymentStatus.PARTIALLY_PAID
                    )

                order_payment_status = order.payment_status

            # Post the accounting entry (Dr Bank / Cr Accounts
            # Receivable). post() only flushes; the single commit
            # below makes the payment, ledger entry, retailer
            # outstanding update, order payment status, journal entry
            # and journal lines one atomic transaction.
            posting_service = JournalPostingService(db)

            posting_service.post(
                JournalEntryCreate(
                    entry_date=entry_date,
                    source_type=(
                        JournalSourceType.CUSTOMER_PAYMENT
                    ),
                    source_id=payment.id,
                    description=(
                        "Customer payment "
                        f"{payment.reference_number or payment.id}"
                    ),
                    lines=[
                        JournalLineCreate(
                            account_code=PostingAccounts.BANK,
                            debit_amount=payment.amount,
                            credit_amount=Decimal("0.00"),
                            narration="Bank receipt",
                        ),
                        JournalLineCreate(
                            account_code=(
                                PostingAccounts
                                .ACCOUNTS_RECEIVABLE
                            ),
                            debit_amount=Decimal("0.00"),
                            credit_amount=payment.amount,
                            narration="Customer payment",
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
                order_payment_status,
            )

        except HTTPException:
            db.rollback()
            raise

        except IntegrityError as exc:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "The payment could not be posted because it "
                    "conflicts with an existing financial record"
                ),
            ) from exc

        except Exception:
            db.rollback()
            raise