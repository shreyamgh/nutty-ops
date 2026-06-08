from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import SessionLocal

from app.models.sales_rep import SalesRep

from app.schemas.sales_rep_schema import (
    SalesRepCreate,
    SalesRepResponse,
)

router = APIRouter(
    prefix="/sales-reps",
    tags=["Sales Reps"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/", response_model=SalesRepResponse)
def create_sales_rep(
    sales_rep: SalesRepCreate,
    db: Session = Depends(get_db)
):
    new_rep = SalesRep(**sales_rep.model_dump())

    db.add(new_rep)
    db.commit()
    db.refresh(new_rep)

    return new_rep


@router.get("/", response_model=list[SalesRepResponse])
def get_sales_reps(db: Session = Depends(get_db)):
    return db.query(SalesRep).all()