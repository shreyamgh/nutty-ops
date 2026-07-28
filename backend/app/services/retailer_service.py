from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.retailer import Retailer
from app.schemas.retailer_schema import (
    RetailerCreate,
    RetailerUpdate,
)


class RetailerService:
    @staticmethod
    def get_retailer_or_404(
        db: Session,
        retailer_id: UUID,
        lock: bool = False,
    ) -> Retailer:
        query = (
            db.query(Retailer)
            .filter(Retailer.id == retailer_id)
        )

        if lock:
            query = query.with_for_update()

        retailer = query.first()

        if retailer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Retailer not found",
            )

        return retailer

    @staticmethod
    def create_retailer(
        db: Session,
        payload: RetailerCreate,
    ) -> Retailer:
        existing_retailer = (
            db.query(Retailer)
            .filter(Retailer.phone == payload.phone)
            .first()
        )

        if existing_retailer is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "A retailer with this phone number "
                    "already exists"
                ),
            )

        retailer = Retailer(
            business_name=payload.business_name,
            owner_name=payload.owner_name,
            phone=payload.phone,
            city=payload.city,
            outstanding_balance=Decimal("0.00"),
        )

        try:
            db.add(retailer)
            db.commit()
            db.refresh(retailer)

        except IntegrityError:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Retailer could not be created because "
                    "a conflicting record already exists"
                ),
            )

        except Exception:
            db.rollback()
            raise

        return retailer

    @staticmethod
    def get_retailers(
        db: Session,
        business_name: str | None = None,
        phone: str | None = None,
        city: str | None = None,
    ) -> list[Retailer]:
        query = db.query(Retailer)

        if business_name:
            query = query.filter(
                Retailer.business_name.ilike(
                    f"%{business_name.strip()}%"
                )
            )

        if phone:
            query = query.filter(
                Retailer.phone.ilike(
                    f"%{phone.strip()}%"
                )
            )

        if city:
            query = query.filter(
                Retailer.city.ilike(
                    f"%{city.strip()}%"
                )
            )

        return (
            query
            .order_by(Retailer.created_at.desc())
            .all()
        )

    @staticmethod
    def update_retailer(
        db: Session,
        retailer_id: UUID,
        payload: RetailerUpdate,
    ) -> Retailer:
        retailer = RetailerService.get_retailer_or_404(
            db=db,
            retailer_id=retailer_id,
            lock=True,
        )

        update_data = payload.model_dump(
            exclude_unset=True,
        )

        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No retailer fields were provided",
            )

        new_phone = update_data.get("phone")

        if (
            new_phone is not None
            and new_phone != retailer.phone
        ):
            duplicate = (
                db.query(Retailer)
                .filter(
                    Retailer.phone == new_phone,
                    Retailer.id != retailer.id,
                )
                .first()
            )

            if duplicate is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "A retailer with this phone number "
                        "already exists"
                    ),
                )

        for field_name, value in update_data.items():
            setattr(retailer, field_name, value)

        try:
            db.commit()
            db.refresh(retailer)

        except IntegrityError:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Retailer could not be updated because "
                    "a conflicting record already exists"
                ),
            )

        except Exception:
            db.rollback()
            raise

        return retailer

    @staticmethod
    def delete_retailer(
        db: Session,
        retailer_id: UUID,
    ) -> None:
        retailer = RetailerService.get_retailer_or_404(
            db=db,
            retailer_id=retailer_id,
            lock=True,
        )

        if Decimal(
            str(retailer.outstanding_balance or 0)
        ) != Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Retailer cannot be deleted while an "
                    "outstanding balance exists"
                ),
            )

        try:
            db.delete(retailer)
            db.commit()

        except IntegrityError:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Retailer cannot be deleted because "
                    "related records exist"
                ),
            )

        except Exception:
            db.rollback()
            raise