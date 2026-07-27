from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.db import SessionLocal
from app.models.supplier import Supplier
from app.schemas.supplier_schema import (
    SupplierCreate,
    SupplierResponse,
    SupplierUpdate,
)


router = APIRouter(
    prefix="/suppliers",
    tags=["Suppliers"],
)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


def get_supplier_or_404(
    supplier_id: UUID,
    db: Session,
) -> Supplier:
    supplier = (
        db.query(Supplier)
        .filter(Supplier.id == supplier_id)
        .first()
    )

    if supplier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found",
        )

    return supplier


@router.post(
    "/",
    response_model=SupplierResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_supplier(
    supplier_data: SupplierCreate,
    db: Session = Depends(get_db),
):
    existing_supplier = (
        db.query(Supplier)
        .filter(Supplier.phone == supplier_data.phone)
        .first()
    )

    if existing_supplier is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A supplier with this phone number already exists",
        )

    new_supplier = Supplier(**supplier_data.model_dump())

    try:
        db.add(new_supplier)
        db.commit()
        db.refresh(new_supplier)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Supplier could not be created because a unique value already exists",
        )

    return new_supplier


@router.get("/", response_model=list[SupplierResponse])
def get_suppliers(
    business_name: str | None = Query(
        default=None,
        min_length=1,
    ),
    city: str | None = Query(
        default=None,
        min_length=1,
    ),
    phone: str | None = Query(
        default=None,
        min_length=1,
    ),
    db: Session = Depends(get_db),
):
    query = db.query(Supplier)

    if business_name:
        query = query.filter(
            Supplier.business_name.ilike(
                f"%{business_name.strip()}%"
            )
        )

    if city:
        query = query.filter(
            Supplier.city.ilike(
                f"%{city.strip()}%"
            )
        )

    if phone:
        query = query.filter(
            Supplier.phone.ilike(
                f"%{phone.strip()}%"
            )
        )

    return (
        query
        .order_by(Supplier.business_name.asc())
        .all()
    )


@router.get(
    "/{supplier_id}",
    response_model=SupplierResponse,
)
def get_supplier(
    supplier_id: UUID,
    db: Session = Depends(get_db),
):
    return get_supplier_or_404(
        supplier_id=supplier_id,
        db=db,
    )


@router.patch(
    "/{supplier_id}",
    response_model=SupplierResponse,
)
def update_supplier(
    supplier_id: UUID,
    supplier_data: SupplierUpdate,
    db: Session = Depends(get_db),
):
    supplier = get_supplier_or_404(
        supplier_id=supplier_id,
        db=db,
    )

    update_data = supplier_data.model_dump(
        exclude_unset=True,
    )

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No supplier fields were provided for update",
        )

    new_phone = update_data.get("phone")

    if new_phone is not None:
        duplicate_supplier = (
            db.query(Supplier)
            .filter(
                Supplier.phone == new_phone,
                Supplier.id != supplier_id,
            )
            .first()
        )

        if duplicate_supplier is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A supplier with this phone number already exists",
            )

    for field_name, value in update_data.items():
        setattr(supplier, field_name, value)

    try:
        db.commit()
        db.refresh(supplier)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Supplier could not be updated because a unique value already exists",
        )

    return supplier


@router.delete(
    "/{supplier_id}",
    status_code=status.HTTP_200_OK,
)
def delete_supplier(
    supplier_id: UUID,
    db: Session = Depends(get_db),
):
    supplier = get_supplier_or_404(
        supplier_id=supplier_id,
        db=db,
    )

    try:
        db.delete(supplier)
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Supplier cannot be deleted because it is referenced "
                "by procurement transactions"
            ),
        )

    return {
        "message": "Supplier deleted successfully"
    }