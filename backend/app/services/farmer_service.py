from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants.journal_sources import JournalSourceType
from app.core.constants.posting_accounts import PostingAccounts
from app.models.farmer import Farmer
from app.models.farmer_payment import FarmerPayment
from app.models.farmer_procurement import FarmerProcurement
from app.models.product import Product
from app.models.warehouse import Warehouse
from app.schemas.farmer_schema import (
    FarmerCreate,
    FarmerPassbookResponse,
    FarmerPaymentCreate,
    FarmerProcurementCreate,
    FarmerResponse,
)
from app.schemas.journal_schema import (
    JournalEntryCreate,
    JournalLineCreate,
)
from app.services.finance.journal_posting_service import (
    JournalPostingService,
)
from app.services.inventory_service import InventoryService

MONEY_PRECISION = Decimal("0.01")


def money(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


class FarmerService:
    @staticmethod
    def get_farmer_or_404(db: Session, farmer_id: UUID) -> Farmer:
        farmer = db.query(Farmer).filter(Farmer.id == farmer_id).first()
        if not farmer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Farmer record not found",
            )
        return farmer

    @staticmethod
    def create_farmer(db: Session, payload: FarmerCreate) -> Farmer:
        existing = db.query(Farmer).filter(Farmer.farmer_code == payload.farmer_code).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Farmer code '{payload.farmer_code}' already exists",
            )

        farmer = Farmer(**payload.model_dump())
        db.add(farmer)
        db.commit()
        db.refresh(farmer)
        return farmer

    @staticmethod
    def get_farmers(db: Session, village: str | None = None) -> list[Farmer]:
        query = db.query(Farmer)
        if village:
            query = query.filter(Farmer.village.ilike(f"%{village.strip()}%"))
        return query.order_by(Farmer.name.asc()).all()

    @staticmethod
    def get_farmer_passbook(db: Session, farmer_id: UUID) -> FarmerPassbookResponse:
        farmer = FarmerService.get_farmer_or_404(db, farmer_id)
        procurements = (
            db.query(FarmerProcurement)
            .filter(FarmerProcurement.farmer_id == farmer_id)
            .order_by(FarmerProcurement.procurement_date.desc())
            .all()
        )
        payments = (
            db.query(FarmerPayment)
            .filter(FarmerPayment.farmer_id == farmer_id)
            .order_by(FarmerPayment.payment_date.desc())
            .all()
        )
        return FarmerPassbookResponse(
            farmer=FarmerResponse.model_validate(farmer),
            procurements=procurements,
            payments=payments,
        )

    @staticmethod
    def record_procurement(
        db: Session, payload: FarmerProcurementCreate
    ) -> FarmerProcurement:
        existing = (
            db.query(FarmerProcurement)
            .filter(FarmerProcurement.receipt_number == payload.receipt_number)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Receipt number '{payload.receipt_number}' already exists",
            )

        farmer = (
            db.query(Farmer)
            .filter(Farmer.id == payload.farmer_id)
            .with_for_update()
            .first()
        )
        if not farmer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Farmer not found",
            )

        warehouse = db.query(Warehouse).filter(Warehouse.id == payload.warehouse_id).first()
        if not warehouse:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Warehouse not found",
            )

        product = db.query(Product).filter(Product.id == payload.product_id).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )

        # Calculate net weight: gross - deduction (and moisture adjustment if deduction_kg is 0)
        deduction = Decimal(str(payload.deduction_kg))
        if deduction <= Decimal("0.00") and payload.moisture_percentage > Decimal("10.0"):
            # Excess moisture deduction over 10% base
            excess_moisture = payload.moisture_percentage - Decimal("10.0")
            deduction = money(payload.gross_weight_kg * (excess_moisture / Decimal("100.0")))

        net_weight = money(payload.gross_weight_kg - deduction)
        if net_weight <= Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Net procurement weight must be greater than zero after deductions",
            )

        total_amount = money(net_weight * Decimal(str(payload.rate_per_kg)))

        procurement = FarmerProcurement(
            receipt_number=payload.receipt_number.strip().toUpperCase() if hasattr(payload.receipt_number, "toUpperCase") else payload.receipt_number.strip().upper(),
            farmer_id=farmer.id,
            warehouse_id=warehouse.id,
            product_id=product.id,
            procurement_date=payload.procurement_date,
            gross_weight_kg=payload.gross_weight_kg,
            bag_count=payload.bag_count,
            moisture_percentage=payload.moisture_percentage,
            deduction_kg=deduction,
            net_weight_kg=net_weight,
            rate_per_kg=payload.rate_per_kg,
            total_amount=total_amount,
            payment_status="pending",
            quality_grade=payload.quality_grade,
        )

        try:
            db.add(procurement)
            db.flush()

            # 1. Inward physical stock into Inventory
            InventoryService.adjust_stock(
                db=db,
                product_id=product.id,
                warehouse_id=warehouse.id,
                change_quantity=net_weight,
                movement_type="INWARD",
                reference_type="FARMER_PROCUREMENT",
                reference_id=str(procurement.id),
                note=f"Farmgate inward from {farmer.name} ({farmer.village}) - {procurement.receipt_number}",
                allow_create=True,
            )

            # 2. Update Farmer Passbook balances
            farmer.total_procured_kg = money(farmer.total_procured_kg + net_weight)
            farmer.outstanding_balance = money(farmer.outstanding_balance + total_amount)

            # 3. Post to General Ledger: Dr 1200 Inventory / Cr 2000 Accounts Payable
            posting_service = JournalPostingService(db)
            posting_service.post(
                JournalEntryCreate(
                    entry_date=payload.procurement_date,
                    source_type=JournalSourceType.FARMER_PROCUREMENT,
                    source_id=procurement.id,
                    description=f"Farmgate procurement from {farmer.name} ({procurement.receipt_number})",
                    lines=[
                        JournalLineCreate(
                            account_code=PostingAccounts.INVENTORY,
                            debit_amount=total_amount,
                            credit_amount=Decimal("0.00"),
                            narration=f"Raw material inward ({net_weight} kg @ ₹{payload.rate_per_kg})",
                        ),
                        JournalLineCreate(
                            account_code=PostingAccounts.ACCOUNTS_PAYABLE,
                            debit_amount=Decimal("0.00"),
                            credit_amount=total_amount,
                            narration=f"Payable to farmer {farmer.name} ({farmer.village})",
                        ),
                    ],
                )
            )

            db.commit()
            db.refresh(procurement)
            return procurement

        except HTTPException:
            db.rollback()
            raise
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Procurement record conflicts with an existing database entry",
            )
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(e))

    @staticmethod
    def record_payment(db: Session, payload: FarmerPaymentCreate) -> FarmerPayment:
        payment_amount = money(payload.amount)
        if payment_amount <= Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Payment amount must be greater than zero",
            )

        farmer = (
            db.query(Farmer)
            .filter(Farmer.id == payload.farmer_id)
            .with_for_update()
            .first()
        )
        if not farmer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Farmer not found",
            )

        if payment_amount > money(farmer.outstanding_balance):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Payment amount exceeds farmer's outstanding balance of ₹{farmer.outstanding_balance}",
            )

        payment = FarmerPayment(
            farmer_id=farmer.id,
            procurement_id=payload.procurement_id,
            payment_date=payload.payment_date,
            amount=payment_amount,
            payment_method=payload.payment_method,
            reference_number=payload.reference_number,
            remarks=payload.remarks,
        )

        try:
            db.add(payment)
            db.flush()

            farmer.total_paid = money(farmer.total_paid + payment_amount)
            farmer.outstanding_balance = money(farmer.outstanding_balance - payment_amount)

            # If tied to a specific procurement, update its payment_status if fully settled
            if payload.procurement_id:
                proc = db.query(FarmerProcurement).filter(FarmerProcurement.id == payload.procurement_id).first()
                if proc and farmer.outstanding_balance == Decimal("0.00"):
                    proc.payment_status = "paid"

            # Post to General Ledger: Dr 2000 Accounts Payable / Cr 1010 Bank
            posting_service = JournalPostingService(db)
            posting_service.post(
                JournalEntryCreate(
                    entry_date=payload.payment_date,
                    source_type=JournalSourceType.FARMER_PAYMENT,
                    source_id=payment.id,
                    description=f"Farmer payout to {farmer.name} ({payment.reference_number})",
                    lines=[
                        JournalLineCreate(
                            account_code=PostingAccounts.ACCOUNTS_PAYABLE,
                            debit_amount=payment_amount,
                            credit_amount=Decimal("0.00"),
                            narration=f"Settlement of dues for {farmer.name}",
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
                detail="Farmer payment could not be posted due to a unique record conflict",
            )
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(e))
