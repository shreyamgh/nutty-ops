from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.db import SessionLocal
from app.models.product import Product
from app.models.retailer import Retailer
from app.models.order import Order

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):
    total_products = db.query(Product).count()

    low_stock_products = db.query(Product).filter(
        Product.stock_quantity <= Product.reorder_level
    ).count()

    total_retailers = db.query(Retailer).count()

    pending_orders = db.query(Order).filter(
        Order.status == "pending"
    ).count()

    outstanding_payments = db.query(
        func.coalesce(func.sum(Retailer.outstanding_balance), 0)
    ).scalar()

    total_sales = db.query(
        func.coalesce(func.sum(Order.total_amount), 0)
    ).scalar()

    return {
        "total_products": total_products,
        "low_stock_products": low_stock_products,
        "total_retailers": total_retailers,
        "pending_orders": pending_orders,
        "outstanding_payments": outstanding_payments,
        "total_sales": total_sales
    }
@router.get("/low-stock-products")
def get_dashboard_low_stock_products(db: Session = Depends(get_db)):
    products = (
        db.query(Product)
        .filter(Product.stock_quantity <= Product.reorder_level)
        .order_by(Product.stock_quantity.asc())
        .all()
    )

    return [
        {
            "id": product.id,
            "name": product.name,
            "sku": product.sku,
            "stock_quantity": product.stock_quantity,
            "reorder_level": product.reorder_level
        }
        for product in products
    ]


@router.get("/recent-orders")
def get_recent_orders(db: Session = Depends(get_db)):
    orders = (
        db.query(Order, Retailer)
        .join(Retailer, Order.retailer_id == Retailer.id)
        .order_by(Order.created_at.desc())
        .limit(10)
        .all()
    )

    return [
        {
            "order_id": order.id,
            "retailer_name": retailer.business_name,
            "city": retailer.city,
            "total_amount": order.total_amount,
            "status": order.status,
            "payment_status": order.payment_status,
            "created_at": order.created_at
        }
        for order, retailer in orders
    ]