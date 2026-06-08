from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.db import SessionLocal

from app.models.sales_rep import SalesRep
from app.models.retailer import Retailer
from app.models.retail_visit import RetailVisit

from app.schemas.retail_visit_schema import (
    RetailVisitCreate,
    RetailVisitResponse,
)

router = APIRouter(
    prefix="/retail-visits",
    tags=["Retail Visits"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/", response_model=RetailVisitResponse)
def create_retail_visit(
    visit: RetailVisitCreate,
    db: Session = Depends(get_db)
):

    retailer = (
        db.query(Retailer)
        .filter(Retailer.id == visit.retailer_id)
        .first()
    )

    if not retailer:
        raise HTTPException(
            status_code=404,
            detail="Retailer not found"
        )

    rep = (
        db.query(SalesRep)
        .filter(SalesRep.id == visit.sales_rep_id)
        .first()
    )

    if not rep:
        raise HTTPException(
            status_code=404,
            detail="Sales rep not found"
        )

    retail_visit = RetailVisit(
        **visit.model_dump()
    )

    db.add(retail_visit)
    db.commit()
    db.refresh(retail_visit)

    return retail_visit


@router.get("/", response_model=list[RetailVisitResponse])
def get_retail_visits(
    db: Session = Depends(get_db)
):
    return (
        db.query(RetailVisit)
        .order_by(RetailVisit.visit_date.desc())
        .all()
    )