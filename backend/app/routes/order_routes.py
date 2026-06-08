from app.models.inventory import Inventory
from app.models.warehouse import Warehouse
from app.models.inventory_movement import InventoryMovement
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from decimal import Decimal
from app.models.inventory_movement import InventoryMovement

from app.database.db import SessionLocal
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.retailer import Retailer
from app.schemas.order_schema import OrderCreate, OrderResponse
from app.models.inventory_batch import InventoryBatch
from app.models.order_batch_allocation import OrderBatchAllocation

router = APIRouter(prefix="/orders", tags=["Orders"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/", response_model=OrderResponse)
def create_order(order_data: OrderCreate, db: Session = Depends(get_db)):

    retailer = db.query(Retailer).filter(Retailer.id == order_data.retailer_id).first()

    if not retailer:
        raise HTTPException(status_code=404, detail="Retailer not found")

    warehouse = db.query(Warehouse).filter(Warehouse.id == order_data.warehouse_id).first()

    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")

    if not order_data.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")

    new_order = Order(
        retailer_id=order_data.retailer_id,
        status=order_data.status,
        payment_status=order_data.payment_status,
        total_amount=0
    )

    db.add(new_order)
    db.flush()

    total_amount = Decimal("0.00")

    for item in order_data.items:

        product = db.query(Product).filter(Product.id == item.product_id).first()

        if not product:
            raise HTTPException(status_code=404, detail=f"Product not found: {item.product_id}")

        inventory = (
            db.query(Inventory)
            .filter(
                Inventory.product_id == product.id,
                Inventory.warehouse_id == order_data.warehouse_id,
            )
            .first()
        )

        if not inventory:
            raise HTTPException(
                status_code=400,
                detail=f"No inventory found for {product.name} in selected warehouse"
            )

        if inventory.current_stock < item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough stock for {product.name}. Available in warehouse: {inventory.current_stock}"
            )

        unit_price = Decimal(product.price)
        line_total = unit_price * item.quantity

        order_item = OrderItem(
            order_id=new_order.id,
            product_id=product.id,
            quantity=item.quantity,
            unit_price=unit_price,
            line_total=line_total
        )

    remaining_quantity = item.quantity

    fifo_batches = (
    db.query(InventoryBatch)
    .filter(
        InventoryBatch.product_id == product.id,
        InventoryBatch.warehouse_id == order_data.warehouse_id,
        InventoryBatch.status == "ACTIVE",
        InventoryBatch.available_quantity > 0,
    )
    .order_by(InventoryBatch.expiry_date.asc())
    .all()
    )

    for batch in fifo_batches:

        if remaining_quantity <= 0:
         break

    allocation_qty = min(
        batch.available_quantity,
        remaining_quantity
    )

    batch.available_quantity -= allocation_qty

    allocation = OrderBatchAllocation(
        order_id=new_order.id,
        inventory_batch_id=batch.id,
        allocated_quantity=allocation_qty
    )

    db.add(allocation)

    remaining_quantity -= allocation_qty

    if remaining_quantity > 0:
     raise HTTPException(
        status_code=400,
        detail=f"Not enough batch inventory for {product.name}"
    )    

    inventory.current_stock -= item.quantity

    inventory_movement = InventoryMovement(
            product_id=product.id,
            warehouse_id=order_data.warehouse_id,
            change_quantity=-item.quantity,
            movement_type="OUTWARD",
            reference_type="ORDER",
            reference_id=str(new_order.id),
            note=f"Stock reduced for order {new_order.id}"
        )

    db.add(order_item)
    db.add(inventory_movement)

    total_amount += line_total

    new_order.total_amount = total_amount

    if order_data.payment_status == "pending":
        retailer.outstanding_balance += total_amount

    db.commit()
    db.refresh(new_order)

    return new_order


@router.get("/", response_model=list[OrderResponse])
def get_orders(db: Session = Depends(get_db)):
    return db.query(Order).all()


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: UUID, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return order


@router.put("/{order_id}/status")
def update_order_status(order_id: UUID, status: str, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.status = status
    db.commit()

    return {"message": "Order status updated successfully", "status": status}
@router.put("/{order_id}/payment")
def update_payment_status(order_id: UUID, payment_status: str, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    retailer = db.query(Retailer).filter(Retailer.id == order.retailer_id).first()

    if payment_status not in ["pending", "paid"]:
        raise HTTPException(status_code=400, detail="payment_status must be 'pending' or 'paid'")

    if order.payment_status == "pending" and payment_status == "paid":
        retailer.outstanding_balance -= order.total_amount

    if order.payment_status == "paid" and payment_status == "pending":
        retailer.outstanding_balance += order.total_amount

    order.payment_status = payment_status

    db.commit()

    return {
        "message": "Payment status updated successfully",
        "payment_status": payment_status,
        "retailer_outstanding_balance": retailer.outstanding_balance
    }
@router.put("/{order_id}/cancel")
def cancel_order(order_id: UUID, db: Session = Depends(get_db)):

    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status == "cancelled":
        raise HTTPException(status_code=400, detail="Order already cancelled")

    for item in order.items:

        movement = (
            db.query(InventoryMovement)
            .filter(
                InventoryMovement.reference_type == "ORDER",
                InventoryMovement.reference_id == str(order.id),
                InventoryMovement.product_id == item.product_id,
            )
            .first()
        )

        warehouse_id = movement.warehouse_id if movement else None

        if warehouse_id:

            inventory = (
                db.query(Inventory)
                .filter(
                    Inventory.product_id == item.product_id,
                    Inventory.warehouse_id == warehouse_id,
                )
                .first()
            )

            if inventory:

                inventory.current_stock += item.quantity

                inventory_movement = InventoryMovement(
                    product_id=item.product_id,
                    warehouse_id=warehouse_id,
                    change_quantity=item.quantity,
                    movement_type="RETURN",
                    reference_type="ORDER_CANCELLED",
                    reference_id=str(order.id),
                    note=f"Stock restored from cancelled order {order.id}"
                )

                db.add(inventory_movement)

    order.status = "cancelled"

    db.commit()

    return {
        "message": "Order cancelled successfully"
    }