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

        if product.stock_quantity < item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough stock for {product.name}. Available: {product.stock_quantity}"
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

        product.stock_quantity -= item.quantity

        inventory_movement = InventoryMovement(
           product_id=product.id,
           change_quantity=-item.quantity,
           movement_type="order_created",
           note=f"Stock reduced for order {new_order.id}"
        )

        db.add(inventory_movement)

        total_amount += line_total

        db.add(order_item)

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
        raise HTTPException(status_code=400, detail="Order is already cancelled")

    retailer = db.query(Retailer).filter(Retailer.id == order.retailer_id).first()

    for item in order.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if product:
            product.stock_quantity += item.quantity
            inventory_movement = InventoryMovement(
              product_id=product.id,
              change_quantity=item.quantity,
              movement_type="order_cancelled",
              note=f"Stock restored from cancelled order {order.id}"
            )

            db.add(inventory_movement)

    if order.payment_status == "pending":
        retailer.outstanding_balance -= order.total_amount

    order.status = "cancelled"

    db.commit()

    return {
        "message": "Order cancelled successfully",
        "order_id": order.id,
        "status": order.status
    }