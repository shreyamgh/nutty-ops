from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database.db import SessionLocal
from app.models.product import Product
from app.models.purchase_order import PurchaseOrder
from app.models.purchase_order_item import PurchaseOrderItem
from app.models.supplier import Supplier
from app.models.warehouse import Warehouse
from app.schemas.purchase_order_schema import (
    PurchaseOrderCreate,
    PurchaseOrderResponse,
)


router = APIRouter(
    prefix="/purchase-orders",
    tags=["Purchase Orders"],
)


VALID_PURCHASE_ORDER_STATUSES = {
    "draft",
    "approved",
    "cancelled",
    "partially_received",
    "received",
}

MONEY_PRECISION = Decimal("0.01")


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


def money(value: Decimal) -> Decimal:
    return value.quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


def get_purchase_order_or_404(
    purchase_order_id: UUID,
    db: Session,
) -> PurchaseOrder:
    purchase_order = (
        db.query(PurchaseOrder)
        .options(
            selectinload(PurchaseOrder.items)
        )
        .filter(
            PurchaseOrder.id == purchase_order_id
        )
        .first()
    )

    if purchase_order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Purchase order not found",
        )

    return purchase_order


@router.post(
    "/",
    response_model=PurchaseOrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    db: Session = Depends(get_db),
):
    existing_purchase_order = (
        db.query(PurchaseOrder)
        .filter(
            PurchaseOrder.po_number == payload.po_number
        )
        .first()
    )

    if existing_purchase_order is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Purchase order number already exists",
        )

    supplier = (
        db.query(Supplier)
        .filter(
            Supplier.id == payload.supplier_id
        )
        .first()
    )

    if supplier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found",
        )

    warehouse = (
        db.query(Warehouse)
        .filter(
            Warehouse.id == payload.warehouse_id
        )
        .first()
    )

    if warehouse is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found",
        )

    product_ids = [
        item.product_id
        for item in payload.items
    ]

    products = (
        db.query(Product)
        .filter(
            Product.id.in_(product_ids)
        )
        .all()
    )

    products_by_id = {
        product.id: product
        for product in products
    }

    missing_product_ids = [
        str(product_id)
        for product_id in product_ids
        if product_id not in products_by_id
    ]

    if missing_product_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": "One or more products were not found",
                "product_ids": missing_product_ids,
            },
        )

    purchase_order = PurchaseOrder(
        po_number=payload.po_number,
        supplier_id=payload.supplier_id,
        warehouse_id=payload.warehouse_id,
        order_date=payload.order_date,
        expected_delivery_date=payload.expected_delivery_date,
        status="draft",
        payment_status=payload.payment_status,
        notes=payload.notes,
        subtotal=Decimal("0.00"),
        tax_amount=Decimal("0.00"),
        total_amount=Decimal("0.00"),
    )

    try:
        db.add(purchase_order)
        db.flush()

        subtotal = Decimal("0.00")
        total_tax = Decimal("0.00")
        grand_total = Decimal("0.00")

        for item_payload in payload.items:
            quantity = Decimal(
                str(item_payload.quantity)
            )

            unit_cost = money(
                Decimal(str(item_payload.unit_cost))
            )

            tax_rate = Decimal(
                str(item_payload.tax_rate)
            )

            line_subtotal = money(
                quantity * unit_cost
            )

            item_tax = money(
                line_subtotal
                * tax_rate
                / Decimal("100")
            )

            line_total = money(
                line_subtotal + item_tax
            )

            purchase_order_item = PurchaseOrderItem(
                purchase_order_id=purchase_order.id,
                product_id=item_payload.product_id,
                quantity=item_payload.quantity,
                unit_cost=unit_cost,
                tax_rate=tax_rate,
                line_subtotal=line_subtotal,
                tax_amount=item_tax,
                line_total=line_total,
            )

            db.add(purchase_order_item)

            subtotal += line_subtotal
            total_tax += item_tax
            grand_total += line_total

        purchase_order.subtotal = money(subtotal)
        purchase_order.tax_amount = money(total_tax)
        purchase_order.total_amount = money(grand_total)

        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Purchase order could not be created because "
                "a unique or related record conflict occurred"
            ),
        )

    except Exception:
        db.rollback()
        raise

    return get_purchase_order_or_404(
        purchase_order_id=purchase_order.id,
        db=db,
    )


@router.get(
    "/",
    response_model=list[PurchaseOrderResponse],
)
def get_purchase_orders(
    supplier_id: UUID | None = None,
    warehouse_id: UUID | None = None,
    purchase_order_status: str | None = Query(
        default=None,
        alias="status",
    ),
    payment_status: str | None = None,
    po_number: str | None = None,
    order_date_from: date | None = None,
    order_date_to: date | None = None,
    db: Session = Depends(get_db),
):
    query = (
        db.query(PurchaseOrder)
        .options(
            selectinload(PurchaseOrder.items)
        )
    )

    if supplier_id is not None:
        query = query.filter(
            PurchaseOrder.supplier_id == supplier_id
        )

    if warehouse_id is not None:
        query = query.filter(
            PurchaseOrder.warehouse_id == warehouse_id
        )

    if purchase_order_status is not None:
        normalized_status = (
            purchase_order_status.strip().lower()
        )

        if normalized_status not in VALID_PURCHASE_ORDER_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid purchase order status",
            )

        query = query.filter(
            PurchaseOrder.status == normalized_status
        )

    if payment_status is not None:
        normalized_payment_status = (
            payment_status.strip().lower()
        )

        valid_payment_statuses = {
            "pending",
            "partially_paid",
            "paid",
        }

        if normalized_payment_status not in valid_payment_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid payment status",
            )

        query = query.filter(
            PurchaseOrder.payment_status
            == normalized_payment_status
        )

    if po_number:
        query = query.filter(
            PurchaseOrder.po_number.ilike(
                f"%{po_number.strip()}%"
            )
        )

    if order_date_from is not None:
        query = query.filter(
            PurchaseOrder.order_date >= order_date_from
        )

    if order_date_to is not None:
        query = query.filter(
            PurchaseOrder.order_date <= order_date_to
        )

    if (
        order_date_from is not None
        and order_date_to is not None
        and order_date_from > order_date_to
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "order_date_from cannot be after "
                "order_date_to"
            ),
        )

    return (
        query
        .order_by(
            PurchaseOrder.created_at.desc()
        )
        .all()
    )


@router.get(
    "/{purchase_order_id}",
    response_model=PurchaseOrderResponse,
)
def get_purchase_order(
    purchase_order_id: UUID,
    db: Session = Depends(get_db),
):
    return get_purchase_order_or_404(
        purchase_order_id=purchase_order_id,
        db=db,
    )


@router.put(
    "/{purchase_order_id}/approve",
    response_model=PurchaseOrderResponse,
)
def approve_purchase_order(
    purchase_order_id: UUID,
    db: Session = Depends(get_db),
):
    purchase_order = get_purchase_order_or_404(
        purchase_order_id=purchase_order_id,
        db=db,
    )

    if purchase_order.status == "approved":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Purchase order is already approved",
        )

    if purchase_order.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Only a draft purchase order can be approved"
            ),
        )

    purchase_order.status = "approved"

    db.commit()
    db.refresh(purchase_order)

    return purchase_order


@router.put(
    "/{purchase_order_id}/cancel",
    response_model=PurchaseOrderResponse,
)
def cancel_purchase_order(
    purchase_order_id: UUID,
    db: Session = Depends(get_db),
):
    purchase_order = get_purchase_order_or_404(
        purchase_order_id=purchase_order_id,
        db=db,
    )

    if purchase_order.status == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Purchase order is already cancelled",
        )

    if purchase_order.status not in {
        "draft",
        "approved",
    }:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Purchase order cannot be cancelled "
                "after receiving has started"
            ),
        )

    purchase_order.status = "cancelled"

    db.commit()
    db.refresh(purchase_order)

    return purchase_order