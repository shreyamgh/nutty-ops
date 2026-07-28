from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.constants.finance import CustomerLedgerEntryType
from app.models.customer_ledger import CustomerLedger
from app.models.order import Order
from app.models.retailer import Retailer

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.core.constants.payment_status import PaymentStatus
from app.models.customer_payment import CustomerPayment
from app.schemas.customer_receivable_schema import (
    CustomerPaymentCreate,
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

        existing_entry = (
            db.query(CustomerLedger)
            .filter(
                CustomerLedger.order_id == order.id,
                CustomerLedger.entry_type
                == CustomerLedgerEntryType.SALE,
            )
            .first()
        )

        if existing_entry is not None:
            return existing_entry

        retailer = (
            db.query(Retailer)
            .filter(Retailer.id == order.retailer_id)
            .with_for_update()
            .first()
        )

        if retailer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Retailer linked to sales order was not found",
            )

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
        ledger entry, reduces retailer outstanding, and updates the
        linked order payment status when an order is supplied.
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

            ledger_entry = CustomerLedger(
                retailer_id=retailer.id,
                order_id=(
                    order.id
                    if order is not None
                    else None
                ),
                payment_id=payment.id,
                entry_type=(
                    CustomerLedgerEntryType.PAYMENT
                ),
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