import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import importlib
import pkgutil
from datetime import date
from decimal import Decimal
from uuid import uuid4
import app.models

for m in pkgutil.iter_modules(app.models.__path__):
    importlib.import_module(f"app.models.{m.name}")

from app.database.db import SessionLocal
from app.models.product import Product
from app.models.production_batch import ProductionBatch
from app.models.warehouse import Warehouse

from app.schemas.farmer_schema import (
    FarmerCreate,
    FarmerPaymentCreate,
    FarmerProcurementCreate,
)
from app.schemas.quality_schema import BatchQualityLabRecordCreate
from app.schemas.shg_schema import (
    SHGGroupCreate,
    SHGJobWorkCreate,
    SHGPaymentCreate,
)
from app.services.farmer_service import FarmerService
from app.services.finance.financial_reports_service import (
    FinancialReportsService,
)
from app.services.quality_service import QualityService
from app.services.shg_service import SHGService


def run_test():
    db = SessionLocal()
    print("=" * 70)
    print("  TESTING FEATURES 1, 2, AND 3: FARMER, SHG LABOR & LAB QUALITY")
    print("=" * 70)

    warehouse = db.query(Warehouse).first()
    raw_peanut = db.query(Product).filter(Product.product_type == "RAW_MATERIAL").first()
    latest_batch = db.query(ProductionBatch).order_by(ProductionBatch.created_at.desc()).first()

    assert warehouse is not None, "Warehouse required"
    assert raw_peanut is not None, "Raw peanut product required"

    # -------------------------------------------------------------------------
    # 1. Feature 1: Farmgate Farmer Procurement & Payout
    # -------------------------------------------------------------------------
    print("\n[1] FEATURE 1: FARMGATE FARMER PROCUREMENT")
    farmer_code = f"FARM-UNN-{uuid4().hex[:4].upper()}"
    farmer = FarmerService.create_farmer(
        db=db,
        payload=FarmerCreate(
            farmer_code=farmer_code,
            name="Ram Prasad Verma",
            village="Miyanganj, Unnao",
            phone="9876501234",
            bank_account_number="112233445566",
            ifsc_code="SBIN0001234",
        ),
    )
    print(f"Registered Unnao Farmer: {farmer.name} ({farmer.farmer_code}, {farmer.village})")

    receipt_num = f"FPR-{uuid4().hex[:6].upper()}"
    proc = FarmerService.record_procurement(
        db=db,
        payload=FarmerProcurementCreate(
            receipt_number=receipt_num,
            farmer_id=farmer.id,
            warehouse_id=warehouse.id,
            product_id=raw_peanut.id,
            procurement_date=date.today(),
            gross_weight_kg=Decimal("500.00"),
            bag_count=10,
            moisture_percentage=Decimal("8.5"),
            deduction_kg=Decimal("5.00"),
            rate_per_kg=Decimal("75.00"),
            quality_grade="ORGANIC_DESI",
        ),
    )
    print(f"Procured Groundnuts: Net {proc.net_weight_kg} kg @ ₹{proc.rate_per_kg}/kg -> ₹{proc.total_amount}")
    print(f"Farmer Outstanding Balance: ₹{proc.total_amount}")

    pay_ref = f"FPAY-{uuid4().hex[:6].upper()}"
    payment = FarmerService.record_payment(
        db=db,
        payload=FarmerPaymentCreate(
            farmer_id=farmer.id,
            procurement_id=proc.id,
            payment_date=date.today(),
            amount=Decimal("20000.00"),
            payment_method="bank_transfer",
            reference_number=pay_ref,
            remarks="Direct bank transfer for groundnut harvest",
        ),
    )
    db.refresh(farmer)
    print(f"Disbursed Farmer Payout: ₹{payment.amount} (Ref: {pay_ref})")
    print(f"Remaining Farmer Balance: ₹{farmer.outstanding_balance}")
    assert farmer.outstanding_balance == proc.total_amount - payment.amount

    passbook = FarmerService.get_farmer_passbook(db=db, farmer_id=farmer.id)
    print(f"Farmer Passbook verified: {len(passbook.procurements)} procurement(s), {len(passbook.payments)} payment(s)")

    # -------------------------------------------------------------------------
    # 2. Feature 2: Women SHG Batch Labor & Job-Work
    # -------------------------------------------------------------------------
    print("\n[2] FEATURE 2: WOMEN SHG BATCH LABOR & WAGE ACCOUNTING")
    shg_name = f"Ganga Mahila SHG - Unnao ({uuid4().hex[:4].upper()})"
    shg = SHGService.create_shg_group(
        db=db,
        payload=SHGGroupCreate(
            name=shg_name,
            leader_name="Chandkali",
            village="Sikandarpur, Unnao",
            member_count=12,
            phone="9876509876",
        ),
    )
    print(f"Registered Women SHG Group: {shg.name} (Leader: {shg.leader_name}, {shg.member_count} members)")

    job_num = f"JW-{uuid4().hex[:6].upper()}"
    job_work = SHGService.record_job_work(
        db=db,
        payload=SHGJobWorkCreate(
            job_number=job_num,
            shg_id=shg.id,
            production_batch_id=latest_batch.id if latest_batch else None,
            work_type="PRIMARY_SHELLING",
            units_processed=Decimal("495.00"),
            unit="kg",
            rate_per_unit=Decimal("8.00"),
            date_completed=date.today(),
        ),
    )
    print(f"Recorded SHG Job-Work: {job_work.work_type} of {job_work.units_processed} kg @ ₹{job_work.rate_per_unit}/kg")
    print(f"Direct Labor Capitalized into Inventory: ₹{job_work.labor_cost}")

    shg_pay_ref = f"SHGPAY-{uuid4().hex[:6].upper()}"
    shg_pay = SHGService.record_payment(
        db=db,
        payload=SHGPaymentCreate(
            shg_id=shg.id,
            job_work_id=job_work.id,
            payment_date=date.today(),
            amount=job_work.labor_cost,
            payment_method="bank_transfer",
            reference_number=shg_pay_ref,
            remarks="Full wage settlement for pod shelling batch",
        ),
    )
    db.refresh(shg)
    print(f"Disbursed Full SHG Wages: ₹{shg_pay.amount} (Ref: {shg_pay_ref})")
    print(f"Remaining SHG Outstanding: ₹{shg.outstanding_payable}")
    assert shg.outstanding_payable == Decimal("0.00")

    # -------------------------------------------------------------------------
    # 3. Feature 3: Farm-to-Jar Traceability & CSIR-NABL Lab Vault
    # -------------------------------------------------------------------------
    print("\n[3] FEATURE 3: CSIR-NABL LAB VAULT & FARM-TO-JAR TRACEABILITY")
    if latest_batch:
        cert_num = f"CSIR-NABL-{uuid4().hex[:6].upper()}"
        lab_record = QualityService.record_lab_certificate(
            db=db,
            payload=BatchQualityLabRecordCreate(
                production_batch_id=latest_batch.id,
                lab_name="CSIR-NABL Certified Food Testing Laboratory",
                certificate_number=cert_num,
                test_date=date.today(),
                aflatoxin_b1_ppb=Decimal("0.00"),
                total_aflatoxin_ppb=Decimal("0.00"),
                protein_percentage=Decimal("25.60"),
                moisture_percentage=Decimal("1.20"),
                palm_oil_detected=False,
                artificial_preservatives_detected=False,
                test_status="PASSED",
                lab_report_url=f"https://nuttyvillage.in/certificates/{cert_num}.pdf",
                notes="Certified clean-label: Zero palm oil, zero aflatoxins, 25.6% natural protein.",
            ),
        )
        print(f"Attached CSIR-NABL Certificate: {lab_record.certificate_number} to Batch {latest_batch.batch_code}")

        trace = QualityService.get_public_trace(db=db, batch_code=latest_batch.batch_code)
        print(f"\nPublic Consumer Traceability View (QR Target):")
        print(f"  Batch Code:           {trace.batch_code}")
        print(f"  Product:              {trace.product_name} ({trace.product_sku})")
        print(f"  Origin Story:         {trace.origin_story[:65]}...")
        print(f"  Processing Community: {trace.processing_community[:65]}...")
        print(f"  Lab Verified:         {trace.is_lab_certified} ({trace.lab_name})")
        print(f"  Aflatoxin Status:     {trace.aflatoxin_status}")
        print(f"  Protein Content:      {trace.protein_content}")
        print(f"  Clean-Label Verified: {trace.clean_label_verified}")
        assert trace.clean_label_verified is True
        assert trace.is_lab_certified is True

    # -------------------------------------------------------------------------
    # 4. Financial Reconciliation Check
    # -------------------------------------------------------------------------
    print("\n[4] FINAL RECONCILIATION AUDIT")
    tb = FinancialReportsService.get_trial_balance(db)
    bs = FinancialReportsService.get_balance_sheet(db)
    print(f"Trial Balance: Debits ₹{tb.total_debits} | Credits ₹{tb.total_credits} | Balanced: {tb.is_balanced}")
    print(f"Balance Sheet: Assets ₹{bs.assets.total} | Liab+Equity ₹{bs.total_liabilities_and_equity} | Balanced: {bs.is_balanced}")

    assert tb.is_balanced, "Trial Balance must remain balanced after Farmer & SHG postings!"
    assert bs.is_balanced, "Balance Sheet must remain balanced!"

    print("\n" + "=" * 70)
    print("  ALL TESTS PASSED: FEATURES 1, 2, AND 3 VERIFIED SUCCESSFULLY")
    print("=" * 70)


if __name__ == "__main__":
    run_test()
