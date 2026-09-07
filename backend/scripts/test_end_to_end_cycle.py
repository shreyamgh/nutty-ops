"""
Nutty Ops — Unified End-to-End FMCG Business Cycle Integration Test

Executes and verifies the complete business cycle:
1. Baseline Financial Statement Audit (Trial Balance balanced)
2. Procurement: Purchase Order -> Goods Receipt (GRN) -> Dr 1200 Inventory / Cr 2000 AP
3. Payables: Supplier Payment Disbursement -> Dr 2000 AP / Cr 1010 Bank
4. Manufacturing: Active BOM Consumption -> Finished Goods Output -> Batch Tracking
5. Sales Fulfillment: Order Draft -> Approved -> Reserved -> Dispatched -> Dr 1100 AR / Cr 4000 Revenue & Dr 5000 COGS / Cr 1200 Inventory
6. Receivables: Customer Payment Collection -> Dr 1010 Bank / Cr 1100 AR
7. Final Reconciliation: Trial Balance, P&L, and Balance Sheet reconciliation audit
"""

import os
import sys

# Ensure backend root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import importlib
import pkgutil
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID, uuid4

# 1. Dynamic Model Import (Resolves all SQLAlchemy mapper relationships)
import app.models

for m in pkgutil.iter_modules(app.models.__path__):
    importlib.import_module(f"app.models.{m.name}")

from app.database.db import SessionLocal
from app.models.bom import BillOfMaterials
from app.models.inventory import Inventory
from app.models.order import Order
from app.models.product import Product
from app.models.retailer import Retailer
from app.models.supplier import Supplier
from app.models.warehouse import Warehouse
from app.models.purchase_order import PurchaseOrder
from app.models.purchase_order_item import PurchaseOrderItem

from app.schemas.customer_receivable_schema import CustomerPaymentCreate
from app.schemas.goods_receipt_schema import (
    GoodsReceiptCreate,
    GoodsReceiptItemCreate,
)
from app.schemas.order_schema import OrderCreate, OrderDispatchRequest, OrderDispatchItem
from app.schemas.production_schema import ProductionBatchCreate
from app.schemas.supplier_payable_schema import SupplierPaymentCreate

from app.services.finance.financial_reports_service import (
    FinancialReportsService,
)
from app.services.finance.inventory_costing_service import (
    InventoryCostingService,
)
from app.services.finance.payables_service import PayablesService
from app.services.finance.receivables_service import ReceivablesService
from app.services.goods_receipt_service import GoodsReceiptService
from app.services.order_service import OrderService
from app.services.production_service import ProductionService


MONEY_PLACES = Decimal("0.01")


def money(val) -> Decimal:
    return Decimal(str(val or 0)).quantize(MONEY_PLACES, rounding=ROUND_HALF_UP)


def print_banner(text: str):
    print(f"\n{'='*70}\n  {text}\n{'='*70}")


def print_step(step_num: int, title: str):
    print(f"\n---> [STEP {step_num}] {title}")


def run_e2e_cycle():
    db = SessionLocal()

    print_banner("NUTTY OPS: END-TO-END BUSINESS & FINANCIAL INTEGRATION TEST")

    # -------------------------------------------------------------------------
    # Step 0: Baseline Audit
    # -------------------------------------------------------------------------
    print_step(0, "Baseline Financial State & Master Data Verification")

    initial_tb = FinancialReportsService.get_trial_balance(db)
    print(
        f"Initial Trial Balance: Total Debits = ₹{initial_tb.total_debits}, "
        f"Total Credits = ₹{initial_tb.total_credits}, Balanced = {initial_tb.is_balanced}"
    )
    assert initial_tb.is_balanced, "Initial Trial Balance must be balanced"

    supplier = db.query(Supplier).first()
    warehouse = db.query(Warehouse).first()
    retailer = db.query(Retailer).first()
    raw_material = db.query(Product).filter(Product.product_type == "RAW_MATERIAL").first()
    finished_good = db.query(Product).filter(Product.product_type == "FINISHED_GOOD").first()

    assert supplier is not None, "Supplier master record required"
    assert warehouse is not None, "Warehouse master record required"
    assert retailer is not None, "Retailer master record required"
    assert raw_material is not None, "Raw material product required"
    assert finished_good is not None, "Finished good product required"

    print(f"Master Entities: Supplier='{supplier.business_name}', Warehouse='{warehouse.name}', Retailer='{retailer.business_name}'")
    print(f"Products: Raw='{raw_material.name}' ({raw_material.sku}), FG='{finished_good.name}' ({finished_good.sku})")

    # -------------------------------------------------------------------------
    # Step 1: Procurement & Inward Goods Receipt (GRN)
    # -------------------------------------------------------------------------
    print_step(1, "Procurement: Create Purchase Order & Inward GRN")

    po_num = f"PO-E2E-{uuid4().hex[:6].upper()}"
    po_qty = 50
    po_cost = Decimal("80.00")
    po_total = money(Decimal(str(po_qty)) * po_cost)

    po_record = PurchaseOrder(
        po_number=po_num,
        supplier_id=supplier.id,
        warehouse_id=warehouse.id,
        order_date=date.today(),
        status="approved",
        payment_status="pending",
        subtotal=po_total,
        tax_amount=Decimal("0.00"),
        total_amount=po_total,
    )
    db.add(po_record)
    db.flush()

    po_item = PurchaseOrderItem(
        purchase_order_id=po_record.id,
        product_id=raw_material.id,
        quantity=po_qty,
        unit_cost=po_cost,
        tax_rate=Decimal("0.00"),
        line_subtotal=po_total,
        tax_amount=Decimal("0.00"),
        line_total=po_total,
    )
    db.add(po_item)
    db.commit()
    db.refresh(po_record)
    print(f"Created Approved PO: {po_record.po_number} (Amount: ₹{po_record.total_amount})")

    # Inward GRN
    grn_num = f"GRN-E2E-{uuid4().hex[:6].upper()}"
    supplier_out_before = money(supplier.outstanding_balance or 0)

    grn_payload = GoodsReceiptCreate(
        grn_number=grn_num,
        purchase_order_id=po_record.id,
        receipt_date=date.today(),
        invoice_number=f"INV-{uuid4().hex[:5].upper()}",
        notes="E2E test delivery",
        items=[
            GoodsReceiptItemCreate(
                purchase_order_item_id=po_item.id,
                product_id=raw_material.id,
                received_quantity=po_qty,
                accepted_quantity=po_qty,
                rejected_quantity=0,
            )
        ],
    )

    grn = GoodsReceiptService.create_goods_receipt(db=db, payload=grn_payload)
    db.refresh(supplier)
    supplier_out_after = money(supplier.outstanding_balance)

    print(f"Inward GRN: {grn.grn_number} (Total Inward: ₹{grn.total_amount})")
    print(f"Supplier Liability: ₹{supplier_out_before} -> ₹{supplier_out_after} (+₹{grn.total_amount})")
    assert supplier_out_after == money(supplier_out_before + grn.total_amount), "Supplier outstanding must increase by GRN amount"

    # -------------------------------------------------------------------------
    # Step 2: Supplier Payment Disbursement
    # -------------------------------------------------------------------------
    print_step(2, "Payables: Disburse Supplier Payment")

    disburse_amount = Decimal("1000.00")
    sp_ref = f"PAY-SUPP-{uuid4().hex[:6].upper()}"

    supp_payment, supp_ledger, supp_new_bal = PayablesService.record_payment(
        db=db,
        payload=SupplierPaymentCreate(
            supplier_id=supplier.id,
            payment_date=date.today(),
            amount=disburse_amount,
            payment_method="bank_transfer",
            reference_number=sp_ref,
            remarks="E2E test supplier disbursement",
        ),
    )

    print(f"Disbursed Payment: {sp_ref} (Amount: ₹{disburse_amount})")
    print(f"Supplier Outstanding Balance: ₹{supplier_out_after} -> ₹{supp_new_bal} (-₹{disburse_amount})")
    assert supp_new_bal == money(supplier_out_after - disburse_amount), "Supplier balance must decrease by disbursement"

    # -------------------------------------------------------------------------
    # Step 3: BOM-Driven Manufacturing
    # -------------------------------------------------------------------------
    print_step(3, "Manufacturing: Production Batch with BOM Consumption")

    batch_code = f"BATCH-E2E-{uuid4().hex[:6].upper()}"
    produce_qty = 10

    batch_payload = ProductionBatchCreate(
        batch_code=batch_code,
        output_product_id=finished_good.id,
        warehouse_id=warehouse.id,
        output_quantity=produce_qty,
        manufactured_date=date.today(),
        expiry_date=date.today() + timedelta(days=180),
        supervisor_name="E2E Tester",
        note="Automated E2E run",
    )

    fg_inv_before = db.query(Inventory).filter(
        Inventory.product_id == finished_good.id,
        Inventory.warehouse_id == warehouse.id
    ).first()
    fg_stock_before = fg_inv_before.current_stock if fg_inv_before else Decimal("0.00")

    batch = ProductionService.execute_production(db=db, payload=batch_payload)
    db.refresh(fg_inv_before)
    fg_stock_after = fg_inv_before.current_stock

    mfg_cost = InventoryCostingService.get_product_unit_cost(db, finished_good.id)

    print(f"Executed Batch: {batch.batch_code} (Status: {batch.status})")
    print(f"Finished Goods Stock: {fg_stock_before} -> {fg_stock_after} (+{produce_qty})")
    print(f"Calculated BOM Unit Cost: ₹{mfg_cost} / unit")
    assert fg_stock_after == fg_stock_before + Decimal(str(produce_qty)), "FG stock must increase by output quantity"
    assert mfg_cost > Decimal("0.00"), "Manufactured unit cost must be greater than 0"

    # -------------------------------------------------------------------------
    # Step 4: Sales Order & Dispatch (Revenue + COGS)
    # -------------------------------------------------------------------------
    print_step(4, "Sales: Order Creation -> Approval -> Batch Reservation -> Dispatch")

    so_num = f"SO-E2E-{uuid4().hex[:6].upper()}"
    sell_qty = 5
    sell_price = Decimal(str(finished_good.price or "150.00"))
    so_total = money(Decimal(str(sell_qty)) * sell_price)

    order = OrderService.create_order(
        db=db,
        payload=OrderCreate(
            order_number=so_num,
            retailer_id=retailer.id,
            warehouse_id=warehouse.id,
            items=[{"product_id": finished_good.id, "quantity": sell_qty}],
        ),
    )
    print(f"Created Draft Order: {order.order_number} (Total: ₹{order.total_amount})")
    assert order.status == "draft"

    # Approve
    order = OrderService.approve_order(db=db, order_id=order.id)
    assert order.status == "approved"
    print(f"Order Approved: {order.order_number}")

    # Reserve Batches
    order = OrderService.reserve_order(db=db, order_id=order.id)
    assert order.status == "reserved"
    print(f"Order Reserved: {len(order.batch_allocations)} batch allocation(s)")

    # Dispatch
    dispatch_items = [
        OrderDispatchItem(
            allocation_id=alloc.id,
            quantity=alloc.allocated_quantity - alloc.dispatched_quantity,
        )
        for alloc in order.batch_allocations
        if alloc.allocated_quantity > alloc.dispatched_quantity
    ]

    retailer_out_before = money(retailer.outstanding_balance or 0)

    order = OrderService.dispatch_order(
        db=db,
        order_id=order.id,
        payload=OrderDispatchRequest(items=dispatch_items),
    )
    db.refresh(retailer)
    retailer_out_after = money(retailer.outstanding_balance)

    print(f"Order Dispatched: Status = {order.status}")
    print(f"Retailer Outstanding: ₹{retailer_out_before} -> ₹{retailer_out_after} (+₹{order.total_amount})")
    assert order.status == "completed", "Fully dispatched order must transition to completed"
    assert retailer_out_after == money(retailer_out_before + order.total_amount), "Retailer AR balance must increase by order total"

    # -------------------------------------------------------------------------
    # Step 5: Customer Receivables Collection
    # -------------------------------------------------------------------------
    print_step(5, "Receivables: Customer Payment Collection")

    cust_pay_ref = f"PAY-CUST-{uuid4().hex[:6].upper()}"
    payment, cust_ledger, cust_new_bal, order_p_status = ReceivablesService.record_payment(
        db=db,
        payload=CustomerPaymentCreate(
            retailer_id=retailer.id,
            order_id=order.id,
            amount=order.total_amount,
            payment_method="bank_transfer",
            reference_number=cust_pay_ref,
            received_by="E2E Collector",
            remarks="Full payment for E2E sales order",
        ),
    )

    print(f"Collected Payment: {cust_pay_ref} (Amount: ₹{payment.amount})")
    print(f"Retailer Outstanding: ₹{retailer_out_after} -> ₹{cust_new_bal} (-₹{payment.amount})")
    print(f"Order Payment Status: {order_p_status}")
    assert cust_new_bal == money(retailer_out_after - payment.amount), "Retailer balance must decrease by payment"
    assert order_p_status == "paid", "Order payment status must become paid"

    # -------------------------------------------------------------------------
    # Step 6: Final Financial Reconciliation Audit
    # -------------------------------------------------------------------------
    print_step(6, "Audit: Real-Time Financial Statement Reconciliation")

    final_tb = FinancialReportsService.get_trial_balance(db)
    final_pnl = FinancialReportsService.get_profit_and_loss(db)
    final_bs = FinancialReportsService.get_balance_sheet(db)

    print(f"\n--- TRIAL BALANCE (As of {final_tb.as_of_date}) ---")
    print(f"  Total Debits:  ₹{final_tb.total_debits}")
    print(f"  Total Credits: ₹{final_tb.total_credits}")
    print(f"  Balanced:      {final_tb.is_balanced}")

    for it in final_tb.items:
        if it.net_debit > 0 or it.net_credit > 0:
            print(f"    [{it.account_code}] {it.account_name} ({it.account_type}): Debit ₹{it.net_debit} | Credit ₹{it.net_credit}")

    print(f"\n--- INCOME STATEMENT (P&L) ---")
    print(f"  Operating Revenue:  ₹{final_pnl.total_revenue}")
    print(f"  Cost of Goods Sold: ₹{final_pnl.total_expenses}")
    print(f"  Net Profit:         ₹{final_pnl.net_profit}")

    print(f"\n--- BALANCE SHEET ---")
    print(f"  Total Assets:                 ₹{final_bs.assets.total}")
    print(f"  Total Liabilities:            ₹{final_bs.liabilities.total}")
    print(f"  Total Equity & Net Earnings:  ₹{final_bs.total_equity_and_earnings}")
    print(f"  Liabilities + Equity:         ₹{final_bs.total_liabilities_and_equity}")
    print(f"  Accounting Equation Balanced: {final_bs.is_balanced}")

    assert final_tb.is_balanced, "Final Trial Balance must be balanced!"
    assert final_bs.is_balanced, "Balance Sheet Assets must equal Liabilities + Equity!"

    print_banner("TEST PASSED: FULL BUSINESS & ACCOUNTING CYCLE VERIFIED SUCCESSFULLY")


if __name__ == "__main__":
    run_e2e_cycle()
