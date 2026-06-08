from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date
from datetime import date, timedelta
from app.models.order import Order

from app.database.db import SessionLocal

from app.models.sales_rep import SalesRep
from app.models.retailer import Retailer
from app.models.retail_visit import RetailVisit

router = APIRouter(
    prefix="/retail-analytics",
    tags=["Retail Analytics"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/summary")
def get_retail_summary(db: Session = Depends(get_db)):
    today = date.today()

    total_sales_reps = db.query(SalesRep).count()
    total_retailers = db.query(Retailer).count()
    total_visits = db.query(RetailVisit).count()

    visits_today = (
        db.query(RetailVisit)
        .filter(RetailVisit.visit_date == today)
        .count()
    )

    followups_pending = (
        db.query(RetailVisit)
        .filter(
            RetailVisit.follow_up_date >= today
        )
        .count()
    )

    return {
        "total_sales_reps": total_sales_reps,
        "total_retailers": total_retailers,
        "total_visits": total_visits,
        "visits_today": visits_today,
        "followups_pending": followups_pending
    }


@router.get("/followups")
def get_followups(db: Session = Depends(get_db)):
    today = date.today()

    results = (
        db.query(RetailVisit, Retailer, SalesRep)
        .join(Retailer, RetailVisit.retailer_id == Retailer.id)
        .join(SalesRep, RetailVisit.sales_rep_id == SalesRep.id)
        .filter(RetailVisit.follow_up_date >= today)
        .order_by(RetailVisit.follow_up_date.asc())
        .all()
    )

    return [
        {
            "retailer_id": retailer.id,
            "retailer_name": retailer.business_name,
            "sales_rep_id": sales_rep.id,
            "sales_rep_name": sales_rep.name,
            "follow_up_date": visit.follow_up_date,
            "outcome": visit.outcome,
            "remarks": visit.remarks
        }
        for visit, retailer, sales_rep in results
    ]


@router.get("/sales-rep-performance")
def get_sales_rep_performance(db: Session = Depends(get_db)):
    results = (
        db.query(
            SalesRep.id,
            SalesRep.name,
            SalesRep.region,
            func.count(RetailVisit.id).label("total_visits")
        )
        .outerjoin(RetailVisit, SalesRep.id == RetailVisit.sales_rep_id)
        .group_by(SalesRep.id, SalesRep.name, SalesRep.region)
        .order_by(func.count(RetailVisit.id).desc())
        .all()
    )

    return [
        {
            "sales_rep_id": row.id,
            "sales_rep_name": row.name,
            "region": row.region,
            "total_visits": row.total_visits
        }
        for row in results
    ]

@router.get("/retailer-health")
def get_retailer_health(db: Session = Depends(get_db)):
    today = date.today()

    retailers = db.query(Retailer).all()

    health_data = []

    for retailer in retailers:
        orders = (
            db.query(Order)
            .filter(
                Order.retailer_id == retailer.id,
                Order.status != "cancelled"
            )
            .order_by(Order.created_at.desc())
            .all()
        )

        total_orders = len(orders)

        total_revenue = sum(
            float(order.total_amount) for order in orders
        )

        last_order_date = None
        days_since_last_order = None
        health_status = "NO_ORDERS"

        if orders:
            last_order_date = orders[0].created_at.date()
            days_since_last_order = (today - last_order_date).days

            if days_since_last_order < 30:
                health_status = "ACTIVE"
            elif days_since_last_order <= 60:
                health_status = "AT_RISK"
            else:
                health_status = "INACTIVE"

        health_data.append({
            "retailer_id": retailer.id,
            "retailer_name": retailer.business_name,
            "city": retailer.city,
            "total_orders": total_orders,
            "total_revenue": total_revenue,
            "last_order_date": last_order_date,
            "days_since_last_order": days_since_last_order,
            "health_status": health_status,
            "outstanding_balance": float(retailer.outstanding_balance)
        })

    return health_data