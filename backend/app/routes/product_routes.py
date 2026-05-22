from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.db import SessionLocal
from app.models.product import Product
from app.schemas.product_schema import ProductCreate, ProductResponse
from app.models.inventory_movement import InventoryMovement

router = APIRouter(prefix="/products", tags=["Products"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/", response_model=ProductResponse)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    existing_product = db.query(Product).filter(Product.sku == product.sku).first()

    if existing_product:
        raise HTTPException(status_code=400, detail="Product with this SKU already exists")

    new_product = Product(**product.model_dump())
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return new_product


@router.get("/", response_model=list[ProductResponse])
def get_products(db: Session = Depends(get_db)):
    return db.query(Product).all()


@router.get("/low-stock", response_model=list[ProductResponse])
def get_low_stock_products(db: Session = Depends(get_db)):
    return db.query(Product).filter(Product.stock_quantity <= Product.reorder_level).all()


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: UUID, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(product_id: UUID, updated_product: ProductCreate, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    for key, value in updated_product.model_dump().items():
        setattr(product, key, value)

    db.commit()
    db.refresh(product)
    return product


@router.delete("/{product_id}")
def delete_product(product_id: UUID, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    db.delete(product)
    db.commit()

    return {"message": "Product deleted successfully"}
@router.put("/{product_id}/stock")
def update_product_stock(product_id: UUID, new_stock_quantity: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if new_stock_quantity < 0:
        raise HTTPException(status_code=400, detail="Stock quantity cannot be negative")
    
    old_stock_quantity = product.stock_quantity
    change_quantity = new_stock_quantity - old_stock_quantity

    product.stock_quantity = new_stock_quantity

    inventory_movement = InventoryMovement(
    product_id=product.id,
    change_quantity=change_quantity,
    movement_type="manual_adjustment",
    note=f"Manual stock adjustment from {old_stock_quantity} to {new_stock_quantity}"
    )

    db.add(inventory_movement)

    db.commit()
    db.refresh(product)

    return {
        "message": "Stock updated successfully",
        "product_id": product.id,
        "name": product.name,
        "stock_quantity": product.stock_quantity,
        "reorder_level": product.reorder_level,
        "is_low_stock": product.stock_quantity <= product.reorder_level
    }