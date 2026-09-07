from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.constants.journal_sources import JournalSourceType
from app.core.constants.posting_accounts import PostingAccounts
from app.models.bom import BillOfMaterials
from app.models.bom_item import BillOfMaterialsItem
from app.models.goods_receipt_item import GoodsReceiptItem
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.schemas.journal_schema import (
    JournalEntryCreate,
    JournalLineCreate,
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


class InventoryCostingService:
    @classmethod
    def get_product_unit_cost(cls, db: Session, product_id: UUID) -> Decimal:
        """
        Calculate unit cost:
        1. If FINISHED_GOOD, compute from active BOM ingredients.
        2. If RAW_MATERIAL / PACKAGING, compute weighted-average from Goods Receipts.
        """
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return Decimal("0.00")

        # Case A: Finished Good -> Calculate from active BOM
        if product.product_type == "FINISHED_GOOD":
            bom = (
                db.query(BillOfMaterials)
                .filter(
                    BillOfMaterials.finished_product_id == product.id,
                    BillOfMaterials.is_active.is_(True),
                )
                .first()
            )
            if bom:
                bom_cost = Decimal("0.00")
                for item in db.query(BillOfMaterialsItem).filter(BillOfMaterialsItem.bom_id == bom.id).all():
                    mat_unit_cost = cls.get_product_unit_cost(db, item.material_product_id)
                    bom_cost += Decimal(str(item.quantity_per_unit)) * mat_unit_cost
                if bom_cost > Decimal("0.00"):
                    return money(bom_cost)

        # Case B: Purchased Raw Material / Packaging -> Weighted Average from GRN
        result = (
            db.query(
                func.coalesce(
                    func.sum(GoodsReceiptItem.line_total) / func.nullif(func.sum(GoodsReceiptItem.accepted_quantity), 0),
                    0,
                )
            )
            .filter(
                GoodsReceiptItem.product_id == product_id,
                GoodsReceiptItem.accepted_quantity > 0,
            )
            .scalar()
        )
        return money(result or Decimal("0.00"))

    @classmethod
    def calculate_order_cogs(cls, db: Session, order: Order) -> Decimal:
        """
        Calculate total cost of goods sold across all items in an order.
        """
        total_cogs = Decimal("0.00")
        items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()

        for item in items:
            unit_cost = cls.get_product_unit_cost(db, item.product_id)
            item_cogs = money(Decimal(str(item.quantity)) * unit_cost)
            total_cogs += item_cogs

        return money(total_cogs)

    @classmethod
    def record_order_cogs(cls, db: Session, order: Order):
        """
        Post COGS journal entry on dispatch: Dr 5000 COGS / Cr 1200 Inventory.
        Flushes only; caller manages transaction commit.
        """
        cogs_amount = cls.calculate_order_cogs(db, order)
        if cogs_amount <= Decimal("0.00"):
            return None

        posting_service = JournalPostingService(db)
        existing_journal = posting_service._find_existing_source_entry(
            source_type=JournalSourceType.DISPATCH,
            source_id=order.id,
        )
        if existing_journal is not None:
            return existing_journal

        entry_date = (
            order.created_at.date()
            if getattr(order, "created_at", None) is not None
            else date.today()
        )

        return posting_service.post(
            JournalEntryCreate(
                entry_date=entry_date,
                source_type=JournalSourceType.DISPATCH,
                source_id=order.id,
                description=f"Cost of Goods Sold for order {order.order_number}",
                lines=[
                    JournalLineCreate(
                        account_code=PostingAccounts.COST_OF_GOODS_SOLD,
                        debit_amount=cogs_amount,
                        credit_amount=Decimal("0.00"),
                        narration=f"COGS for order {order.order_number}",
                    ),
                    JournalLineCreate(
                        account_code=PostingAccounts.INVENTORY,
                        debit_amount=Decimal("0.00"),
                        credit_amount=cogs_amount,
                        narration=f"Inventory reduction for order {order.order_number}",
                    ),
                ],
            )
        )
