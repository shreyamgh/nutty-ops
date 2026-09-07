from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.constants.journal_sources import (
    JournalSourceType,
)
from app.core.constants.payables import (
    SupplierLedgerEntryType,
)
from app.core.constants.posting_accounts import (
    PostingAccounts,
)
from app.models.goods_receipt import GoodsReceipt
from app.models.goods_receipt_item import GoodsReceiptItem
from app.models.purchase_order import PurchaseOrder
from app.models.purchase_order_item import PurchaseOrderItem
from app.models.supplier import Supplier
from app.models.supplier_ledger import (
    SupplierLedger,
)
from app.schemas.goods_receipt_schema import GoodsReceiptCreate
from app.schemas.journal_schema import (
    JournalEntryCreate,
    JournalLineCreate,
)
from app.services.finance.journal_posting_service import (
    JournalPostingService,
)
from app.services.inventory_service import InventoryService
from app.services.notification_service import (
    create_goods_receipt_notification,
)


MONEY_PRECISION = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return value.quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


class GoodsReceiptService:
    @staticmethod
    def get_goods_receipt_or_404(
        db: Session,
        goods_receipt_id: UUID,
    ) -> GoodsReceipt:
        goods_receipt = (
            db.query(GoodsReceipt)
            .options(
                selectinload(GoodsReceipt.items)
            )
            .filter(
                GoodsReceipt.id == goods_receipt_id
            )
            .first()
        )

        if goods_receipt is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Goods receipt not found",
            )

        return goods_receipt

    @staticmethod
    def create_goods_receipt(
        db: Session,
        payload: GoodsReceiptCreate,
    ) -> GoodsReceipt:
        existing_grn = (
            db.query(GoodsReceipt)
            .filter(
                GoodsReceipt.grn_number
                == payload.grn_number
            )
            .first()
        )

        if existing_grn is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="GRN number already exists",
            )

        # Lock the PO so two concurrent receipts cannot
        # over-receive the same order.
        purchase_order = (
            db.query(PurchaseOrder)
            .options(
                selectinload(PurchaseOrder.items)
            )
            .filter(
                PurchaseOrder.id
                == payload.purchase_order_id
            )
            .with_for_update()
            .first()
        )

        if purchase_order is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Purchase order not found",
            )

        if purchase_order.status not in {
            "approved",
            "partially_received",
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Only an approved or partially received "
                    "purchase order can receive goods"
                ),
            )

        if payload.receipt_date < purchase_order.order_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Receipt date cannot be before "
                    "purchase order date"
                ),
            )

        supplier = (
            db.query(Supplier)
            .filter(
                Supplier.id == purchase_order.supplier_id
            )
            .with_for_update()
            .first()
        )

        if supplier is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Supplier not found",
            )

        po_items_by_id = {
            item.id: item
            for item in purchase_order.items
        }

        received_totals = dict(
            db.query(
                GoodsReceiptItem.purchase_order_item_id,
                func.coalesce(
                    func.sum(
                        GoodsReceiptItem.accepted_quantity
                    ),
                    0,
                ),
            )
            .join(
                GoodsReceipt,
                GoodsReceipt.id
                == GoodsReceiptItem.goods_receipt_id,
            )
            .filter(
                GoodsReceipt.purchase_order_id
                == purchase_order.id
            )
            .group_by(
                GoodsReceiptItem.purchase_order_item_id
            )
            .all()
        )

        # Validate every item before changing inventory.
        for receipt_item in payload.items:
            purchase_order_item = po_items_by_id.get(
                receipt_item.purchase_order_item_id
            )

            if purchase_order_item is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=(
                        "Purchase order item was not found "
                        "in the selected purchase order"
                    ),
                )

            if (
                purchase_order_item.product_id
                != receipt_item.product_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "Product does not match the selected "
                        "purchase order item"
                    ),
                )

            previously_accepted = int(
                received_totals.get(
                    purchase_order_item.id,
                    0,
                )
            )

            remaining_quantity = (
                purchase_order_item.quantity
                - previously_accepted
            )

            if receipt_item.accepted_quantity > remaining_quantity:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Accepted quantity exceeds the remaining "
                        "purchase order quantity for product "
                        f"{purchase_order_item.product_id}. "
                        f"Remaining: {remaining_quantity}"
                    ),
                )

        goods_receipt = GoodsReceipt(
            grn_number=payload.grn_number,
            purchase_order_id=purchase_order.id,
            supplier_id=purchase_order.supplier_id,
            warehouse_id=purchase_order.warehouse_id,
            receipt_date=payload.receipt_date,
            invoice_number=payload.invoice_number,
            status="received",
            total_amount=Decimal("0.00"),
            notes=payload.notes,
        )

        receipt_total = Decimal("0.00")
        total_accepted_quantity = 0

        try:
            db.add(goods_receipt)
            db.flush()

            for receipt_item in payload.items:
                purchase_order_item = po_items_by_id[
                    receipt_item.purchase_order_item_id
                ]

                accepted_quantity = Decimal(
                    str(receipt_item.accepted_quantity)
                )

                unit_cost = money(
                    Decimal(
                        str(purchase_order_item.unit_cost)
                    )
                )

                tax_rate = Decimal(
                    str(purchase_order_item.tax_rate)
                )

                line_subtotal = money(
                    accepted_quantity * unit_cost
                )

                tax_amount = money(
                    line_subtotal
                    * tax_rate
                    / Decimal("100")
                )

                line_total = money(
                    line_subtotal + tax_amount
                )

                goods_receipt_item = GoodsReceiptItem(
                    goods_receipt_id=goods_receipt.id,
                    purchase_order_item_id=(
                        purchase_order_item.id
                    ),
                    product_id=receipt_item.product_id,
                    received_quantity=(
                        receipt_item.received_quantity
                    ),
                    accepted_quantity=(
                        receipt_item.accepted_quantity
                    ),
                    rejected_quantity=(
                        receipt_item.rejected_quantity
                    ),
                    unit_cost=unit_cost,
                    line_total=line_total,
                )

                db.add(goods_receipt_item)

                if receipt_item.accepted_quantity > 0:
                    InventoryService.adjust_stock(
                        db=db,
                        product_id=receipt_item.product_id,
                        warehouse_id=purchase_order.warehouse_id,
                        change_quantity=accepted_quantity,
                        movement_type="INWARD",
                        reference_type="GOODS_RECEIPT",
                        reference_id=str(goods_receipt.id),
                        note=(
                            "Accepted through GRN "
                            f"{payload.grn_number}"
                        ),
                        allow_create=True,
                    )

                receipt_total += line_total
                total_accepted_quantity += (
                    receipt_item.accepted_quantity
                )

                received_totals[
                    purchase_order_item.id
                ] = (
                    int(
                        received_totals.get(
                            purchase_order_item.id,
                            0,
                        )
                    )
                    + receipt_item.accepted_quantity
                )

            receipt_total = money(receipt_total)
            goods_receipt.total_amount = receipt_total

            current_balance = money(
                Decimal(
                    str(
                        supplier.outstanding_balance
                        or Decimal("0.00")
                    )
                )
            )            

            new_balance = money(
                current_balance + receipt_total
            )

            supplier.outstanding_balance = new_balance 

            ledger_entry = SupplierLedger(
                supplier_id=supplier.id,
                purchase_order_id=purchase_order.id,
                goods_receipt_id=goods_receipt.id,
                entry_type=SupplierLedgerEntryType.PURCHASE,
                amount=receipt_total,
                balance_after=new_balance,
                remarks=(
                    f"Purchase liability created for "
                    f"GRN {payload.grn_number}"
                ),
            )
            db.add(ledger_entry)
            db.flush()

            # Post to General Ledger: Dr 1200 Inventory / Cr 2000 Accounts Payable
            if receipt_total > Decimal("0.00"):
                posting_service = JournalPostingService(db)
                posting_service.post(
                    JournalEntryCreate(
                        entry_date=payload.receipt_date,
                        source_type=JournalSourceType.GOODS_RECEIPT,
                        source_id=goods_receipt.id,
                        description=f"Purchase liability for GRN {payload.grn_number}",
                        lines=[
                            JournalLineCreate(
                                account_code=PostingAccounts.INVENTORY,
                                debit_amount=receipt_total,
                                credit_amount=Decimal("0.00"),
                                narration=f"Inventory inward for GRN {payload.grn_number}",
                            ),
                            JournalLineCreate(
                                account_code=PostingAccounts.ACCOUNTS_PAYABLE,
                                debit_amount=Decimal("0.00"),
                                credit_amount=receipt_total,
                                narration=f"Payable to {supplier.business_name}",
                            ),
                        ],
                    )
                )

            fully_received = all(
                int(
                    received_totals.get(
                        purchase_order_item.id,
                        0,
                    )
                )
                >= purchase_order_item.quantity
                for purchase_order_item
                in purchase_order.items
            )

            any_received = any(
                int(
                    received_totals.get(
                        purchase_order_item.id,
                        0,
                    )
                )
                > 0
                for purchase_order_item
                in purchase_order.items
            )

            if fully_received:
                purchase_order.status = "received"
            elif any_received:
                purchase_order.status = "partially_received"
            else:
                purchase_order.status = "approved"

            create_goods_receipt_notification(
                db=db,
                grn_number=payload.grn_number,
                supplier_name=supplier.business_name,
                total_amount=float(receipt_total),
                accepted_quantity=total_accepted_quantity,
                auto_commit=False,
            )

            db.commit()

        except IntegrityError:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Goods receipt could not be created because "
                    "a unique or related record conflict occurred"
                ),
            )

        except HTTPException:
            db.rollback()
            raise

        except Exception:
            db.rollback()
            raise

        return GoodsReceiptService.get_goods_receipt_or_404(
            db=db,
            goods_receipt_id=goods_receipt.id,
        )

    @staticmethod
    def get_goods_receipts(
        db: Session,
        purchase_order_id: UUID | None = None,
        supplier_id: UUID | None = None,
        warehouse_id: UUID | None = None,
        grn_number: str | None = None,
    ) -> list[GoodsReceipt]:
        query = (
            db.query(GoodsReceipt)
            .options(
                selectinload(GoodsReceipt.items)
            )
        )

        if purchase_order_id is not None:
            query = query.filter(
                GoodsReceipt.purchase_order_id
                == purchase_order_id
            )

        if supplier_id is not None:
            query = query.filter(
                GoodsReceipt.supplier_id
                == supplier_id
            )

        if warehouse_id is not None:
            query = query.filter(
                GoodsReceipt.warehouse_id
                == warehouse_id
            )

        if grn_number:
            query = query.filter(
                GoodsReceipt.grn_number.ilike(
                    f"%{grn_number.strip()}%"
                )
            )

        return (
            query
            .order_by(
                GoodsReceipt.created_at.desc()
            )
            .all()
        )

    @staticmethod
    def get_goods_receipt(
        db: Session,
        goods_receipt_id: UUID,
    ) -> GoodsReceipt:
        return GoodsReceiptService.get_goods_receipt_or_404(
            db=db,
            goods_receipt_id=goods_receipt_id,
        )