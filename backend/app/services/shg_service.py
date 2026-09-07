from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants.journal_sources import JournalSourceType
from app.core.constants.posting_accounts import PostingAccounts
from app.models.production_batch import ProductionBatch
from app.models.shg_group import SHGGroup
from app.models.shg_job_work import SHGJobWork
from app.models.shg_payment import SHGPayment
from app.schemas.journal_schema import (
    JournalEntryCreate,
    JournalLineCreate,
)
from app.schemas.shg_schema import (
    SHGGroupCreate,
    SHGGroupDetailResponse,
    SHGGroupResponse,
    SHGJobWorkCreate,
    SHGPaymentCreate,
)
from app.services.finance.journal_posting_service import (
    JournalPostingService,
)

MONEY_PRECISION = Decimal("0.01")


def money(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


class SHGService:
    @staticmethod
    def get_shg_or_404(db: Session, shg_id: UUID) -> SHGGroup:
        group = db.query(SHGGroup).filter(SHGGroup.id == shg_id).first()
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="SHG group not found",
            )
        return group

    @staticmethod
    def create_shg_group(db: Session, payload: SHGGroupCreate) -> SHGGroup:
        existing = db.query(SHGGroup).filter(SHGGroup.name == payload.name).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"SHG group '{payload.name}' already exists",
            )

        group = SHGGroup(**payload.model_dump())
        db.add(group)
        db.commit()
        db.refresh(group)
        return group

    @staticmethod
    def get_shg_groups(db: Session) -> list[SHGGroup]:
        return db.query(SHGGroup).order_by(SHGGroup.name.asc()).all()

    @staticmethod
    def get_shg_detail(db: Session, shg_id: UUID) -> SHGGroupDetailResponse:
        group = SHGService.get_shg_or_404(db, shg_id)
        job_works = (
            db.query(SHGJobWork)
            .filter(SHGJobWork.shg_id == shg_id)
            .order_by(SHGJobWork.date_completed.desc())
            .all()
        )
        payments = (
            db.query(SHGPayment)
            .filter(SHGPayment.shg_id == shg_id)
            .order_by(SHGPayment.payment_date.desc())
            .all()
        )
        return SHGGroupDetailResponse(
            group=SHGGroupResponse.model_validate(group),
            job_works=job_works,
            payments=payments,
        )

    @staticmethod
    def record_job_work(db: Session, payload: SHGJobWorkCreate) -> SHGJobWork:
        existing = db.query(SHGJobWork).filter(SHGJobWork.job_number == payload.job_number).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Job work number '{payload.job_number}' already exists",
            )

        group = db.query(SHGGroup).filter(SHGGroup.id == payload.shg_id).with_for_update().first()
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="SHG group not found",
            )

        if payload.production_batch_id:
            batch = db.query(ProductionBatch).filter(ProductionBatch.id == payload.production_batch_id).first()
            if not batch:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Production batch not found",
                )

        labor_cost = money(payload.units_processed * payload.rate_per_unit)
        if labor_cost <= Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Labor cost must be greater than zero",
            )

        job_work = SHGJobWork(
            job_number=payload.job_number.strip().upper(),
            shg_id=group.id,
            production_batch_id=payload.production_batch_id,
            work_type=payload.work_type,
            units_processed=payload.units_processed,
            unit=payload.unit,
            rate_per_unit=payload.rate_per_unit,
            labor_cost=labor_cost,
            payment_status="pending",
            date_completed=payload.date_completed,
        )

        try:
            db.add(job_work)
            db.flush()

            # 1. Update SHG group liability
            group.outstanding_payable = money(group.outstanding_payable + labor_cost)

            # 2. Capitalize labor into inventory cost & record payable liability in GL:
            # Dr 1200 Inventory (Direct Labor Asset) / Cr 2000 Accounts Payable
            posting_service = JournalPostingService(db)
            posting_service.post(
                JournalEntryCreate(
                    entry_date=payload.date_completed,
                    source_type=JournalSourceType.SHG_JOB_WORK,
                    source_id=job_work.id,
                    description=f"SHG processing labor by {group.name} ({job_work.job_number})",
                    lines=[
                        JournalLineCreate(
                            account_code=PostingAccounts.INVENTORY,
                            debit_amount=labor_cost,
                            credit_amount=Decimal("0.00"),
                            narration=f"Capitalized direct labor ({payload.work_type} - {payload.units_processed} {payload.unit})",
                        ),
                        JournalLineCreate(
                            account_code=PostingAccounts.ACCOUNTS_PAYABLE,
                            debit_amount=Decimal("0.00"),
                            credit_amount=labor_cost,
                            narration=f"Payable to SHG group {group.name} (Leader: {group.leader_name})",
                        ),
                    ],
                )
            )

            db.commit()
            db.refresh(job_work)
            return job_work

        except HTTPException:
            db.rollback()
            raise
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Job work record conflicts with an existing database entry",
            )
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(e))

    @staticmethod
    def record_payment(db: Session, payload: SHGPaymentCreate) -> SHGPayment:
        payment_amount = money(payload.amount)
        if payment_amount <= Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Payment amount must be greater than zero",
            )

        group = db.query(SHGGroup).filter(SHGGroup.id == payload.shg_id).with_for_update().first()
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="SHG group not found",
            )

        if payment_amount > money(group.outstanding_payable):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Payment amount exceeds SHG group's outstanding payable of ₹{group.outstanding_payable}",
            )

        payment = SHGPayment(
            shg_id=group.id,
            job_work_id=payload.job_work_id,
            payment_date=payload.payment_date,
            amount=payment_amount,
            payment_method=payload.payment_method,
            reference_number=payload.reference_number,
            remarks=payload.remarks,
        )

        try:
            db.add(payment)
            db.flush()

            group.total_paid = money(group.total_paid + payment_amount)
            group.outstanding_payable = money(group.outstanding_payable - payment_amount)

            if payload.job_work_id:
                jw = db.query(SHGJobWork).filter(SHGJobWork.id == payload.job_work_id).first()
                if jw and group.outstanding_payable == Decimal("0.00"):
                    jw.payment_status = "paid"

            # Post to General Ledger: Dr 2000 Accounts Payable / Cr 1010 Bank
            posting_service = JournalPostingService(db)
            posting_service.post(
                JournalEntryCreate(
                    entry_date=payload.payment_date,
                    source_type=JournalSourceType.SHG_PAYMENT,
                    source_id=payment.id,
                    description=f"SHG wage payout to {group.name} ({payment.reference_number})",
                    lines=[
                        JournalLineCreate(
                            account_code=PostingAccounts.ACCOUNTS_PAYABLE,
                            debit_amount=payment_amount,
                            credit_amount=Decimal("0.00"),
                            narration=f"Disbursement to SHG {group.name} (Bank/UPI)",
                        ),
                        JournalLineCreate(
                            account_code=PostingAccounts.BANK,
                            debit_amount=Decimal("0.00"),
                            credit_amount=payment_amount,
                            narration=f"Bank disbursement ({payload.payment_method})",
                        ),
                    ],
                )
            )

            db.commit()
            db.refresh(payment)
            return payment

        except HTTPException:
            db.rollback()
            raise
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="SHG payment conflicts with an existing database entry",
            )
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(e))
