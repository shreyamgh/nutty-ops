from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.db import SessionLocal
from app.models.retailer import Retailer
from app.schemas.retailer_schema import RetailerCreate, RetailerResponse

router = APIRouter(prefix="/retailers", tags=["Retailers"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/", response_model=RetailerResponse)
def create_retailer(retailer: RetailerCreate, db: Session = Depends(get_db)):
    existing_retailer = db.query(Retailer).filter(Retailer.phone == retailer.phone).first()

    if existing_retailer:
        raise HTTPException(status_code=400, detail="Retailer with this phone already exists")

    new_retailer = Retailer(**retailer.model_dump())
    db.add(new_retailer)
    db.commit()
    db.refresh(new_retailer)
    return new_retailer


@router.get("/", response_model=list[RetailerResponse])
def get_retailers(db: Session = Depends(get_db)):
    return db.query(Retailer).all()


@router.get("/{retailer_id}", response_model=RetailerResponse)
def get_retailer(retailer_id: UUID, db: Session = Depends(get_db)):
    retailer = db.query(Retailer).filter(Retailer.id == retailer_id).first()

    if not retailer:
        raise HTTPException(status_code=404, detail="Retailer not found")

    return retailer


@router.put("/{retailer_id}", response_model=RetailerResponse)
def update_retailer(retailer_id: UUID, updated_retailer: RetailerCreate, db: Session = Depends(get_db)):
    retailer = db.query(Retailer).filter(Retailer.id == retailer_id).first()

    if not retailer:
        raise HTTPException(status_code=404, detail="Retailer not found")

    for key, value in updated_retailer.model_dump().items():
        setattr(retailer, key, value)

    db.commit()
    db.refresh(retailer)
    return retailer


@router.delete("/{retailer_id}")
def delete_retailer(retailer_id: UUID, db: Session = Depends(get_db)):
    retailer = db.query(Retailer).filter(Retailer.id == retailer_id).first()

    if not retailer:
        raise HTTPException(status_code=404, detail="Retailer not found")

    db.delete(retailer)
    db.commit()

    return {"message": "Retailer deleted successfully"}