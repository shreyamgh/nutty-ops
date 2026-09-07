from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.retailer import Retailer
from app.models.warehouse import Warehouse
from app.schemas.order_schema import (
    OrderCreate,
    OrderDispatchRequest,
)
from app.services.inventory_service import InventoryService
from app.models.inventory_batch import InventoryBatch
from app.models.order_batch_allocation import OrderBatchAllocation

from app.core.constants.inventory import (
    InventoryBatchStatus,
    InventoryMovementType,
    InventoryReferenceType,
)
from app.core.constants.order_status import OrderStatus
from app.services.finance.receivables_service import (
    ReceivablesService,
)

from app.services.finance.inventory_costing_service import (
    InventoryCostingService,
)

MONEY_PRECISION = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return value.quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


class OrderService:
    @staticmethod
    def get_reserved_quantity_for_batch(
        db: Session,
        inventory_batch_id: UUID,
    ) -> int:
        reserved_quantity = (
            db.query(
                func.coalesce(
                    func.sum(
                        OrderBatchAllocation.allocated_quantity
                        - OrderBatchAllocation.dispatched_quantity
                    ),
                    0,
                )
            )
            .join(
                Order,
                Order.id == OrderBatchAllocation.order_id,
            )
            .filter(
                OrderBatchAllocation.inventory_batch_id
                == inventory_batch_id,
                OrderBatchAllocation.status == "reserved",
                Order.status.in_(
                    {
                        "reserved",
                        "partially_dispatched",
                    }
                ),
            )
            .scalar()
        )

        return int(reserved_quantity or 0)

    @staticmethod
    def reserve_order(
        db: Session,
        order_id: UUID,
    ) -> Order:
        order = OrderService.get_order_or_404(
            db=db,
            order_id=order_id,
            lock=True,
        )

        if order.status == "reserved":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Sales order is already reserved",
            )

        if order.status == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cancelled sales order cannot be reserved",
            )

        if order.status != "approved":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Only an approved sales order can be reserved"
                ),
            )

        existing_allocations = (
            db.query(OrderBatchAllocation)
            .filter(
                OrderBatchAllocation.order_id == order.id
            )
            .first()
        )

        if existing_allocations is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Batch allocations already exist for this order"
                ),
            )

        try:
            for order_item in order.items:
                remaining_quantity = order_item.quantity

                batches = (
                    db.query(InventoryBatch)
                    .filter(
                        InventoryBatch.product_id
                        == order_item.product_id,
                        InventoryBatch.warehouse_id
                        == order.warehouse_id,
                        InventoryBatch.status == "ACTIVE",
                        InventoryBatch.available_quantity > 0,
                    )
                    .order_by(
                        InventoryBatch.expiry_date.asc(),
                        InventoryBatch.manufactured_date.asc(),
                        InventoryBatch.created_at.asc(),
                    )
                    .with_for_update()
                    .all()
                )

                for batch in batches:
                    if remaining_quantity <= 0:
                        break

                    already_reserved = (
                        OrderService
                        .get_reserved_quantity_for_batch(
                            db=db,
                            inventory_batch_id=batch.id,
                        )
                    )

                    reservable_quantity = (
                        batch.available_quantity
                        - already_reserved
                    )

                    if reservable_quantity <= 0:
                        continue

                    allocation_quantity = min(
                        int(reservable_quantity),
                        remaining_quantity,
                    )

                    allocation = OrderBatchAllocation(
                        order_id=order.id,
                        inventory_batch_id=batch.id,
                        allocated_quantity=allocation_quantity,
                        dispatched_quantity=0,
                        status="reserved",
                    )

                    db.add(allocation)
                    db.flush()

                    remaining_quantity -= allocation_quantity

                if remaining_quantity > 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            "Insufficient reservable batch stock for "
                            f"product {order_item.product_id}. "
                            f"Unfulfilled quantity: "
                            f"{remaining_quantity}."
                        ),
                    )

            order.status = "reserved"

            db.commit()

        except HTTPException:
            db.rollback()
            raise

        except IntegrityError:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sales order reservation conflicts with an "
                    "existing batch allocation"
                ),
            )

        except Exception:
            db.rollback()
            raise

        return OrderService.get_order_or_404(
            db=db,
            order_id=order.id,
        )

    @staticmethod
    def release_reservation(
        db: Session,
        order_id: UUID,
    ) -> Order:
        order = OrderService.get_order_or_404(
            db=db,
            order_id=order_id,
            lock=True,
        )

        if order.status != "reserved":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Only a reserved order can have its "
                    "reservation released"
                ),
            )

        allocations = (
            db.query(OrderBatchAllocation)
            .filter(
                OrderBatchAllocation.order_id == order.id
            )
            .with_for_update()
            .all()
        )

        if not allocations:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No batch reservations exist for this order",
            )

        if any(
            allocation.dispatched_quantity > 0
            for allocation in allocations
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Reservation cannot be released after dispatch "
                    "has started"
                ),
            )

        try:
            for allocation in allocations:
                db.delete(allocation)

            order.status = "approved"

            db.commit()

        except Exception:
            db.rollback()
            raise

        return OrderService.get_order_or_404(
            db=db,
            order_id=order.id,
        )
    
    @staticmethod
    def dispatch_order(
        db: Session,
        order_id: UUID,
        payload: OrderDispatchRequest,
    ) -> Order:
        """
        Dispatch reserved stock from one or more batch allocations.

        This operation:
        - reduces InventoryBatch.available_quantity
        - reduces warehouse Inventory.current_stock
        - creates InventoryMovement records
        - increases allocation.dispatched_quantity
        - changes the order to partially_dispatched or completed
        """

        order = OrderService.get_order_or_404(
            db=db,
            order_id=order_id,
            lock=True,
        )

        if order.status not in {
            OrderStatus.RESERVED,
            OrderStatus.PARTIALLY_DISPATCHED,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Only a reserved or partially dispatched "
                    "sales order can be dispatched"
                ),
            )

        allocation_ids = [
            item.allocation_id
            for item in payload.items
        ]

        allocations = (
            db.query(OrderBatchAllocation)
            .filter(
                OrderBatchAllocation.id.in_(allocation_ids),
                OrderBatchAllocation.order_id == order.id,
            )
            .with_for_update()
            .all()
        )

        allocations_by_id = {
            allocation.id: allocation
            for allocation in allocations
        }

        missing_allocation_ids = [
            allocation_id
            for allocation_id in allocation_ids
            if allocation_id not in allocations_by_id
        ]

        if missing_allocation_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    "One or more batch allocations were not found "
                    "for this sales order: "
                    + ", ".join(
                        str(allocation_id)
                        for allocation_id
                        in missing_allocation_ids
                    )
                ),
            )

        try:
            for dispatch_item in payload.items:
                allocation = allocations_by_id[
                    dispatch_item.allocation_id
                ]

                if allocation.status == "dispatched":
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=(
                            f"Allocation {allocation.id} "
                            "is already fully dispatched"
                        ),
                    )

                remaining_reserved_quantity = (
                    allocation.allocated_quantity
                    - allocation.dispatched_quantity
                )

                if dispatch_item.quantity > remaining_reserved_quantity:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Dispatch quantity exceeds the remaining "
                            f"reserved quantity for allocation "
                            f"{allocation.id}. "
                            f"Remaining reserved quantity: "
                            f"{remaining_reserved_quantity}."
                        ),
                    )

                inventory_batch = (
                    db.query(InventoryBatch)
                    .filter(
                        InventoryBatch.id
                        == allocation.inventory_batch_id
                    )
                    .with_for_update()
                    .first()
                )

                if inventory_batch is None:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=(
                            "Inventory batch linked to allocation "
                            f"{allocation.id} was not found"
                        ),
                    )

                if (
                    inventory_batch.status
                    != InventoryBatchStatus.ACTIVE
                ):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=(
                            f"Inventory batch "
                            f"{inventory_batch.batch_code} is not active"
                        ),
                    )

                if (
                    inventory_batch.product_id
                    not in {
                        item.product_id
                        for item in order.items
                    }
                ):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=(
                            "The allocated inventory batch product "
                            "does not belong to this sales order"
                        ),
                    )

                if (
                    inventory_batch.warehouse_id
                    != order.warehouse_id
                ):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=(
                            "The allocated inventory batch belongs "
                            "to a different warehouse"
                        ),
                    )

                if (
                    inventory_batch.available_quantity
                    < dispatch_item.quantity
                ):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Insufficient available quantity in batch "
                            f"{inventory_batch.batch_code}. "
                            f"Available: "
                            f"{inventory_batch.available_quantity}, "
                            f"requested: {dispatch_item.quantity}."
                        ),
                    )

                inventory_batch.available_quantity -= (
                    dispatch_item.quantity
                )

                InventoryService.adjust_stock(
                    db=db,
                    product_id=inventory_batch.product_id,
                    warehouse_id=inventory_batch.warehouse_id,
                    change_quantity=-Decimal(
                        str(dispatch_item.quantity)
                    ),
                    movement_type=InventoryMovementType.OUTWARD,
                    reference_type=InventoryReferenceType.SALES_ORDER,
                    reference_id=str(order.id),
                    note=(
                        f"Dispatched sales order "
                        f"{order.order_number} from batch "
                        f"{inventory_batch.batch_code}"
                    ),
                    allow_create=False,
                )

                allocation.dispatched_quantity += (
                    dispatch_item.quantity
                )

                if (
                    allocation.dispatched_quantity
                    == allocation.allocated_quantity
                ):
                    allocation.status = "dispatched"
                else:
                    allocation.status = "partially_dispatched"

            db.flush()

            all_allocations = (
                db.query(OrderBatchAllocation)
                .filter(
                    OrderBatchAllocation.order_id == order.id
                )
                .with_for_update()
                .all()
            )

            fully_dispatched = all(
                allocation.dispatched_quantity
                == allocation.allocated_quantity
                for allocation in all_allocations
           )

            any_dispatched = any(
                allocation.dispatched_quantity > 0
                for allocation in all_allocations
            )

            if fully_dispatched:
             order.status = OrderStatus.COMPLETED
             ReceivablesService.record_sale(
                 db=db,
                 order=order,
             )
             InventoryCostingService.record_order_cogs(
                 db=db,
                 order=order,
             )

            elif any_dispatched:
                order.status = (
                OrderStatus.PARTIALLY_DISPATCHED
                )
            else:
                 order.status = OrderStatus.RESERVED


            db.commit()

        except HTTPException:
            db.rollback()
            raise

        except Exception:
            db.rollback()
            raise

        return OrderService.get_order_or_404(
            db=db,
            order_id=order.id,
        )

    @staticmethod
    def create_order(
        db: Session,
        payload: OrderCreate,
    ) -> Order:
        existing_order = (
            db.query(Order)
            .filter(
                Order.order_number
                == payload.order_number
            )
            .first()
        )

        if existing_order is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Sales order number already exists",
            )

        retailer = (
            db.query(Retailer)
            .filter(
                Retailer.id == payload.retailer_id
            )
            .first()
        )

        if retailer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Retailer not found",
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
            .filter(Product.id.in_(product_ids))
            .all()
        )

        products_by_id = {
            product.id: product
            for product in products
        }

        missing_product_ids = [
            product_id
            for product_id in product_ids
            if product_id not in products_by_id
        ]

        if missing_product_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    "One or more products were not found: "
                    + ", ".join(
                        str(product_id)
                        for product_id in missing_product_ids
                    )
                ),
            )

        order = Order(
            order_number=payload.order_number,
            retailer_id=payload.retailer_id,
            warehouse_id=payload.warehouse_id,
            total_amount=Decimal("0.00"),
            status="draft",
            payment_status="pending",
        )

        total_amount = Decimal("0.00")

        try:
            db.add(order)
            db.flush()

            for item_payload in payload.items:
                product = products_by_id[
                    item_payload.product_id
                ]

                unit_price = money(
                    Decimal(str(product.price))
                )

                quantity = Decimal(
                    str(item_payload.quantity)
                )

                line_total = money(
                    unit_price * quantity
                )

                order_item = OrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    quantity=item_payload.quantity,
                    unit_price=unit_price,
                    line_total=line_total,
                )

                db.add(order_item)

                total_amount += line_total

            order.total_amount = money(total_amount)

            db.commit()

        except IntegrityError:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sales order could not be created because "
                    "a conflicting record already exists"
                ),
            )

        except HTTPException:
            db.rollback()
            raise

        except Exception:
            db.rollback()
            raise

        return OrderService.get_order_or_404(
            db=db,
            order_id=order.id,
        )

    @staticmethod
    def get_orders(
        db: Session,
        retailer_id: UUID | None = None,
        warehouse_id: UUID | None = None,
        order_status: str | None = None,
        payment_status: str | None = None,
        order_number: str | None = None,
    ) -> list[Order]:
        query = (
            db.query(Order)
            .options( 
                selectinload(Order.items),
                selectinload(Order.batch_allocations),

            )
        )

        if retailer_id is not None:
            query = query.filter(
                Order.retailer_id == retailer_id
            )

        if warehouse_id is not None:
            query = query.filter(
                Order.warehouse_id == warehouse_id
            )

        if order_status:
            query = query.filter(
                Order.status
                == order_status.strip().lower()
            )

        if payment_status:
            query = query.filter(
                Order.payment_status
                == payment_status.strip().lower()
            )

        if order_number:
            query = query.filter(
                Order.order_number.ilike(
                    f"%{order_number.strip()}%"
                )
            )

        return (
            query
            .order_by(Order.created_at.desc())
            .all()
        )
    
    @staticmethod
    def get_order(
        db: Session,
        order_id: UUID,
    ) -> Order:
        return OrderService.get_order_or_404(
            db=db,
            order_id=order_id,
        )

    @staticmethod
    def get_order_or_404(
        db: Session,
        order_id: UUID,
        lock: bool = False,
    ) -> Order:

        query = (
            db.query(Order)
            .options(
                selectinload(Order.items),
                selectinload(Order.batch_allocations),
            )
            .filter(Order.id == order_id)
        )

        if lock:
            query = query.with_for_update()

        order = query.first()

        if order is None:
            raise HTTPException(
               status_code=status.HTTP_404_NOT_FOUND,
               detail="Sales order not found",
        )

        return order

    @staticmethod
    def approve_order(
        db: Session,
        order_id: UUID,
    ) -> Order:
        order = OrderService.get_order_or_404(
            db=db,
            order_id=order_id,
            lock=True,
        )

        if order.status == "approved":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Sales order is already approved",
            )

        if order.status == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Cancelled sales order cannot be approved"
                ),
            )

        if order.status != "draft":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Only a draft sales order can be approved"
                ),
            )

        if not order.items:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Sales order must contain at least one item"
                ),
            )

        try:
            order.status = "approved"
            db.commit()

        except Exception:
            db.rollback()
            raise

        return OrderService.get_order_or_404(
            db=db,
            order_id=order.id,
        )

    @staticmethod
    def cancel_order(
        db: Session,
        order_id: UUID,
    ) -> Order:
        order = OrderService.get_order_or_404(
            db=db,
            order_id=order_id,
            lock=True,
        )
        if order.status == "reserved":
            allocations = (
                db.query(OrderBatchAllocation)
                .filter(
                    OrderBatchAllocation.order_id == order.id
                )
                .with_for_update()
                .all()
            )

            if any(
                allocation.dispatched_quantity > 0
                for allocation in allocations
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "Order cannot be cancelled after dispatch "
                        "has started"
                    ),
                )

            for allocation in allocations:
                db.delete(allocation)
        

        if order.status == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Sales order is already cancelled",
            )

        if order.status not in {
            "draft",
            "approved",
            "reserved",
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sales order cannot be cancelled "
                    "in its current status"
                ),
            )

        try:
            order.status = "cancelled"
            db.commit()

        except Exception:
            db.rollback()
            raise

        return OrderService.get_order_or_404(
            db=db,
            order_id=order.id,
        )