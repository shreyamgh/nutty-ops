from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.schemas.product_schema import (
    ProductCreate,
    ProductResponse,
    ProductStockUpdate,
    ProductStockUpdateResponse,
    ProductUpdate,
)
from app.services.product_service import ProductService

router = APIRouter(
    prefix="/products",
    tags=["Products"],
)


@router.post(
    "/",
    response_model=ProductResponse,
    status_code=201,
)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
):
    return ProductService.create_product(
        db=db,
        payload=payload,
    )


@router.get(
    "/",
    response_model=list[ProductResponse],
)
def get_products(
    product_type: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return ProductService.get_products(
        db=db,
        product_type=product_type,
        search=search,
    )


@router.get(
    "/low-stock",
    response_model=list[ProductResponse],
)
def get_low_stock_products(
    db: Session = Depends(get_db),
):
    return ProductService.get_low_stock_products(db)


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
)
def get_product(
    product_id: UUID,
    db: Session = Depends(get_db),
):
    return ProductService.get_product(
        db=db,
        product_id=product_id,
    )


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
)
def update_product(
    product_id: UUID,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
):
    return ProductService.update_product(
        db=db,
        product_id=product_id,
        payload=payload,
    )


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
)
def replace_product(
    product_id: UUID,
    payload: ProductCreate,
    db: Session = Depends(get_db),
):
    update_payload = ProductUpdate(
        name=payload.name,
        sku=payload.sku,
        category=payload.category,
        product_type=payload.product_type,
        price=payload.price,
        reorder_level=payload.reorder_level,
    )

    return ProductService.update_product(
        db=db,
        product_id=product_id,
        payload=update_payload,
    )


@router.put(
    "/{product_id}/stock",
    response_model=ProductStockUpdateResponse,
)
def update_product_stock(
    product_id: UUID,
    payload: ProductStockUpdate,
    db: Session = Depends(get_db),
):
    return ProductService.update_product_stock(
        db=db,
        product_id=product_id,
        new_stock_quantity=payload.new_stock_quantity,
    )


@router.delete("/{product_id}")
def delete_product(
    product_id: UUID,
    db: Session = Depends(get_db),
):
    return ProductService.delete_product(
        db=db,
        product_id=product_id,
    )