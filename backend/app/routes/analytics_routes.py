from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.db import SessionLocal
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.retailer import Retailer

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/sales-summary")
def get_sales_summary(db: Session = Depends(get_db)):
    total_orders = db.query(Order).count()

    pending_orders = db.query(Order).filter(Order.status == "pending").count()

    cancelled_orders = db.query(Order).filter(Order.status == "cancelled").count()

    paid_orders = db.query(Order).filter(Order.payment_status == "paid").count()

    total_revenue = db.query(
        func.coalesce(func.sum(Order.total_amount), 0)
    ).filter(Order.status != "cancelled").scalar()

    return {
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "cancelled_orders": cancelled_orders,
        "paid_orders": paid_orders,
        "total_revenue": total_revenue
    }


@router.get("/top-products")
def get_top_products(db: Session = Depends(get_db)):
    results = (
        db.query(
            Product.id,
            Product.name,
            Product.sku,
            func.sum(OrderItem.quantity).label("total_quantity_sold"),
            func.sum(OrderItem.line_total).label("total_revenue")
        )
        .join(OrderItem, Product.id == OrderItem.product_id)
        .join(Order, Order.id == OrderItem.order_id)
        .filter(Order.status != "cancelled")
        .group_by(Product.id, Product.name, Product.sku)
        .order_by(func.sum(OrderItem.quantity).desc())
        .all()
    )

    return [
        {
            "product_id": row.id,
            "name": row.name,
            "sku": row.sku,
            "total_quantity_sold": row.total_quantity_sold,
            "total_revenue": row.total_revenue
        }
        for row in results
    ]


@router.get("/top-retailers")
def get_top_retailers(db: Session = Depends(get_db)):
    results = (
        db.query(
            Retailer.id,
            Retailer.business_name,
            Retailer.city,
            func.count(Order.id).label("total_orders"),
            func.sum(Order.total_amount).label("total_purchase_value")
        )
        .join(Order, Retailer.id == Order.retailer_id)
        .filter(Order.status != "cancelled")
        .group_by(Retailer.id, Retailer.business_name, Retailer.city)
        .order_by(func.sum(Order.total_amount).desc())
        .all()
    )

    return [
        {
            "retailer_id": row.id,
            "business_name": row.business_name,
            "city": row.city,
            "total_orders": row.total_orders,
            "total_purchase_value": row.total_purchase_value
        }
        for row in results
    ]