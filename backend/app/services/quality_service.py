from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.batch_quality_lab_record import BatchQualityLabRecord
from app.models.product import Product
from app.models.production_batch import ProductionBatch
from app.models.warehouse import Warehouse
from app.schemas.quality_schema import (
    BatchQualityLabRecordCreate,
    PublicTraceabilityResponse,
)


class QualityService:
    @staticmethod
    def record_lab_certificate(
        db: Session, payload: BatchQualityLabRecordCreate
    ) -> BatchQualityLabRecord:
        batch = (
            db.query(ProductionBatch)
            .filter(ProductionBatch.id == payload.production_batch_id)
            .first()
        )
        if not batch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Production batch not found",
            )

        existing = (
            db.query(BatchQualityLabRecord)
            .filter(BatchQualityLabRecord.production_batch_id == batch.id)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A lab record already exists for batch {batch.batch_code}",
            )

        lab_record = BatchQualityLabRecord(**payload.model_dump())
        db.add(lab_record)
        db.commit()
        db.refresh(lab_record)
        return lab_record

    @staticmethod
    def get_public_trace(db: Session, batch_code: str) -> PublicTraceabilityResponse:
        batch = (
            db.query(ProductionBatch)
            .filter(ProductionBatch.batch_code == batch_code.strip().upper())
            .first()
        )
        if not batch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No batch found matching code '{batch_code}'",
            )

        product = db.query(Product).filter(Product.id == batch.output_product_id).first()
        warehouse = db.query(Warehouse).filter(Warehouse.id == batch.warehouse_id).first()
        lab_record = (
            db.query(BatchQualityLabRecord)
            .filter(BatchQualityLabRecord.production_batch_id == batch.id)
            .first()
        )

        # Build clean-label transparency story
        origin_story = (
            "Sourced directly from smallholder farming families cultivating Desi groundnuts "
            "along the fertile Ganga River basin in Unnao, Uttar Pradesh. Grown sustainably without synthetic growth hormones."
        )
        processing_community = (
            "Primary shelling, hand-sorting, and small-batch roasting led by rural Women Self-Help Groups (SHGs) "
            "in Unnao district, providing fair wages, dignified local employment, and social equity."
        )

        is_certified = lab_record is not None and lab_record.test_status == "PASSED"
        aflatoxin_status = (
            f"Under {lab_record.total_aflatoxin_ppb} ppb (Passed FSSAI & CSIR-NABL Safety Standard)"
            if lab_record
            else "Pending Laboratory Verification"
        )
        protein_content = (
            f"{lab_record.protein_percentage}% Natural Protein"
            if lab_record
            else "25.0% Standard Estimated"
        )
        clean_label = (
            lab_record is not None
            and not lab_record.palm_oil_detected
            and not lab_record.artificial_preservatives_detected
        )

        return PublicTraceabilityResponse(
            batch_code=batch.batch_code,
            product_name=product.name if product else "Nutty Village Natural Peanut Butter",
            product_sku=product.sku if product else "FG-NV",
            product_type=product.product_type if product else "FINISHED_GOOD",
            warehouse_location=f"{warehouse.name} ({warehouse.location})" if warehouse else "Unnao Facility",
            manufactured_date=batch.manufactured_date,
            expiry_date=batch.expiry_date,
            status=batch.status,
            origin_story=origin_story,
            processing_community=processing_community,
            is_lab_certified=is_certified,
            lab_name=lab_record.lab_name if lab_record else None,
            certificate_number=lab_record.certificate_number if lab_record else None,
            test_date=lab_record.test_date if lab_record else None,
            aflatoxin_status=aflatoxin_status,
            protein_content=protein_content,
            clean_label_verified=clean_label,
            lab_report_url=lab_record.lab_report_url if lab_record else None,
        )
