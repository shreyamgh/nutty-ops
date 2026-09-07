"""
Nutty Ops — Model Context Protocol (MCP) Enterprise Tools Definition

Provides JSON-RPC 2.0 schemas and handlers for operational ERP tools:
- General Ledger & Financial Reporting
- Inventory & BOM Requirements Analysis
- Farmgate Sourcing & Farmer Passbook
- Batch Manufacturing Execution
- Sales Order Fulfillment & Dispatch
- CSIR-NABL Quality & Clean-Label Traceability
"""

import json
from decimal import Decimal
from typing import Any, Dict, List
from uuid import UUID

from sqlalchemy.orm import Session

import app.models  # Ensures all SQLAlchemy models and relationships are registered
from app.database.db import SessionLocal
from app.models.inventory import Inventory
from app.models.order import Order
from app.models.product import Product
from app.models.production_batch import ProductionBatch
from app.models.warehouse import Warehouse
from app.schemas.farmer_schema import FarmerProcurementCreate
from app.schemas.order_schema import OrderDispatchItem, OrderDispatchRequest
from app.schemas.production_schema import ProductionBatchCreate
from app.services.bom_service import BOMService
from app.services.farmer_service import FarmerService
from app.services.finance.financial_reports_service import (
    FinancialReportsService,
)
from app.services.finance.inventory_costing_service import (
    InventoryCostingService,
)
from app.services.order_service import OrderService
from app.services.production_service import ProductionService
from app.services.quality_service import QualityService


class DecimalEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, Decimal):
            return float(o)
        if isinstance(o, UUID):
            return str(o)
        return super().default(o)


# -----------------------------------------------------------------------------
# MCP Tool Manifest
# -----------------------------------------------------------------------------
MCP_TOOLS = [
    {
        "name": "get_financial_overview",
        "description": "Retrieves the live double-entry Trial Balance, P&L (revenue, COGS, net margin), and Balance Sheet, verifying accounting equation balance.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "check_bom_material_requirements",
        "description": "Analyzes raw material requirements and warehouse stock feasibility for manufacturing a target quantity of a finished good.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product_sku": {
                    "type": "string",
                    "description": "SKU of the finished good (e.g. 'FG-001')",
                },
                "planned_quantity": {
                    "type": "number",
                    "description": "Number of finished units to produce (e.g. 50)",
                },
            },
            "required": ["product_sku", "planned_quantity"],
        },
    },
    {
        "name": "execute_production_run",
        "description": "Executes an automated manufacturing batch run. Automatically consumes BOM raw materials from warehouse stock and adds finished goods with calculated unit costs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "batch_code": {
                    "type": "string",
                    "description": "Unique batch identifier (e.g. 'BATCH-PB-101')",
                },
                "product_sku": {
                    "type": "string",
                    "description": "Finished good SKU (e.g. 'FG-001')",
                },
                "quantity": {
                    "type": "integer",
                    "description": "Output quantity in units",
                },
                "supervisor_name": {
                    "type": "string",
                    "description": "Name of supervising lead (e.g. 'Aman Kumar')",
                },
            },
            "required": ["batch_code", "product_sku", "quantity"],
        },
    },
    {
        "name": "query_batch_traceability",
        "description": "Retrieves the complete consumer farm-to-jar provenance, farmer origin story, women SHG processing notes, and CSIR-NABL lab testing status for a batch.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "batch_code": {
                    "type": "string",
                    "description": "Production batch code (e.g. 'BATCH-E2E-06B395')",
                },
            },
            "required": ["batch_code"],
        },
    },
    {
        "name": "inward_farmer_groundnuts",
        "description": "Inwards direct smallholder groundnut harvest from Unnao farmers into warehouse inventory, auto-calculating deductions and posting Dr Inventory / Cr AP to the General Ledger.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "receipt_number": {
                    "type": "string",
                    "description": "Receipt slip # (e.g. 'FPR-1001')",
                },
                "farmer_code": {
                    "type": "string",
                    "description": "Registered farmer code (e.g. 'FARM-UNN-59CB')",
                },
                "gross_weight_kg": {
                    "type": "number",
                    "description": "Gross weighed crop in kg",
                },
                "moisture_percentage": {
                    "type": "number",
                    "description": "Moisture content % (standard 8-10%)",
                },
                "rate_per_kg": {
                    "type": "number",
                    "description": "Agreed price per kg (e.g. 75.00)",
                },
            },
            "required": ["receipt_number", "farmer_code", "gross_weight_kg", "rate_per_kg"],
        },
    },
    {
        "name": "dispatch_sales_order",
        "description": "Dispatches an approved/reserved sales order from inventory batches, transitioning order to completed and atomically recognizing Sales Revenue and COGS in the General Ledger.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "order_number": {
                    "type": "string",
                    "description": "Sales order number (e.g. 'SO-10001')",
                },
            },
            "required": ["order_number"],
        },
    },
]


# -----------------------------------------------------------------------------
# Tool Execution Dispatcher
# -----------------------------------------------------------------------------
def execute_tool(name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    db: Session = SessionLocal()
    try:
        if name == "get_financial_overview":
            tb = FinancialReportsService.get_trial_balance(db)
            pnl = FinancialReportsService.get_profit_and_loss(db)
            bs = FinancialReportsService.get_balance_sheet(db)

            return {
                "trial_balance": {
                    "total_debits": float(tb.total_debits),
                    "total_credits": float(tb.total_credits),
                    "is_balanced": tb.is_balanced,
                },
                "profit_and_loss": {
                    "operating_revenue": float(pnl.total_revenue),
                    "cogs_expenses": float(pnl.total_expenses),
                    "net_profit": float(pnl.net_profit),
                },
                "balance_sheet": {
                    "assets": float(bs.assets.total),
                    "liabilities": float(bs.liabilities.total),
                    "equity_and_earnings": float(bs.total_equity_and_earnings),
                    "is_balanced": bs.is_balanced,
                },
            }

        elif name == "check_bom_material_requirements":
            sku = arguments.get("product_sku", "").strip()
            qty = Decimal(str(arguments.get("planned_quantity", 1)))

            product = db.query(Product).filter(Product.sku == sku).first()
            if not product:
                return {"error": f"Product with SKU '{sku}' not found"}

            boms = BOMService.get_boms(db)
            active_bom = next(
                (b for b in boms if b.finished_product_id == product.id and b.is_active),
                None,
            )
            if not active_bom:
                return {"error": f"No active Bill of Materials found for '{product.name}'"}

            reqs = BOMService.calculate_material_requirements(
                db=db, bom_id=active_bom.id, planned_output_quantity=qty
            )

            warehouse = db.query(Warehouse).first()
            material_analysis = []
            can_produce = True

            for r in reqs:
                mat_id = r["material_product_id"] if isinstance(r, dict) else r.material_product_id
                mat_name = r["material_name"] if isinstance(r, dict) else r.material_name
                mat_sku = r["material_sku"] if isinstance(r, dict) else r.material_sku
                unit = r["unit"] if isinstance(r, dict) else r.unit
                needed = float(r["total_required_quantity"] if isinstance(r, dict) else r.total_required_quantity)

                inv = db.query(Inventory).filter(
                    Inventory.product_id == mat_id,
                    Inventory.warehouse_id == warehouse.id if warehouse else None
                ).first()
                available = float(inv.current_stock if inv else 0)
                sufficient = available >= needed
                if not sufficient:
                    can_produce = False

                material_analysis.append({
                    "material": mat_name,
                    "sku": mat_sku,
                    "needed": needed,
                    "available_in_warehouse": available,
                    "unit": unit,
                    "sufficient_stock": sufficient,
                })

            return {
                "product": product.name,
                "sku": product.sku,
                "planned_quantity": float(qty),
                "active_bom_version": active_bom.version,
                "can_produce": can_produce,
                "materials": material_analysis,
            }

        elif name == "execute_production_run":
            from datetime import date, timedelta
            batch_code = arguments.get("batch_code", "").strip().upper()
            sku = arguments.get("product_sku", "").strip()
            qty = int(arguments.get("quantity", 10))
            supervisor = arguments.get("supervisor_name", "AI Operations Lead")

            product = db.query(Product).filter(Product.sku == sku).first()
            if not product:
                return {"error": f"Product with SKU '{sku}' not found"}

            warehouse = db.query(Warehouse).first()
            if not warehouse:
                return {"error": "No production warehouse found"}

            batch = ProductionService.execute_production(
                db=db,
                payload=ProductionBatchCreate(
                    batch_code=batch_code,
                    output_product_id=product.id,
                    warehouse_id=warehouse.id,
                    output_quantity=qty,
                    manufactured_date=date.today(),
                    expiry_date=date.today() + timedelta(days=180),
                    supervisor_name=supervisor,
                    note="Autonomous run via Nutty Ops MCP Server",
                ),
            )

            unit_cost = InventoryCostingService.get_product_unit_cost(db, product.id)

            return {
                "status": "success",
                "batch_code": batch.batch_code,
                "product": product.name,
                "output_quantity": batch.output_quantity,
                "manufactured_unit_cost": float(unit_cost),
                "total_batch_valuation": float(unit_cost * batch.output_quantity),
                "expiry_date": str(batch.expiry_date),
            }

        elif name == "query_batch_traceability":
            batch_code = arguments.get("batch_code", "").strip().upper()
            trace = QualityService.get_public_trace(db=db, batch_code=batch_code)
            return trace.model_dump()

        elif name == "inward_farmer_groundnuts":
            from datetime import date
            from app.models.farmer import Farmer
            receipt = arguments.get("receipt_number", "").strip().upper()
            fcode = arguments.get("farmer_code", "").strip().upper()
            gross_kg = Decimal(str(arguments.get("gross_weight_kg", 0)))
            moisture = Decimal(str(arguments.get("moisture_percentage", 8.0)))
            rate = Decimal(str(arguments.get("rate_per_kg", 75.0)))

            farmer = db.query(Farmer).filter(Farmer.farmer_code == fcode).first()
            if not farmer:
                return {"error": f"Farmer with code '{fcode}' not found"}

            warehouse = db.query(Warehouse).first()
            raw_crop = db.query(Product).filter(Product.product_type == "RAW_MATERIAL").first()

            proc = FarmerService.record_procurement(
                db=db,
                payload=FarmerProcurementCreate(
                    receipt_number=receipt,
                    farmer_id=farmer.id,
                    warehouse_id=warehouse.id,
                    product_id=raw_crop.id,
                    procurement_date=date.today(),
                    gross_weight_kg=gross_kg,
                    bag_count=max(1, int(gross_kg / Decimal(50))),
                    moisture_percentage=moisture,
                    deduction_kg=Decimal("0.00"),
                    rate_per_kg=rate,
                    quality_grade="ORGANIC_DESI",
                ),
            )

            return {
                "status": "success",
                "receipt_number": proc.receipt_number,
                "farmer": farmer.name,
                "village": farmer.village,
                "net_weight_kg": float(proc.net_weight_kg),
                "total_amount": float(proc.total_amount),
                "posted_to_gl": "Dr 1200 Inventory / Cr 2000 Accounts Payable",
            }

        elif name == "dispatch_sales_order":
            so_num = arguments.get("order_number", "").strip().upper()
            order = db.query(Order).filter(Order.order_number == so_num).first()
            if not order:
                return {"error": f"Sales order '{so_num}' not found"}

            if order.status == "draft":
                order = OrderService.approve_order(db=db, order_id=order.id)
            if order.status == "approved":
                order = OrderService.reserve_order(db=db, order_id=order.id)

            if order.status not in {"reserved", "partially_dispatched"}:
                return {"error": f"Order cannot be dispatched in status '{order.status}'"}

            items = [
                OrderDispatchItem(
                    allocation_id=a.id,
                    quantity=a.allocated_quantity - a.dispatched_quantity,
                )
                for a in order.batch_allocations
                if a.allocated_quantity > a.dispatched_quantity
            ]

            dispatched = OrderService.dispatch_order(
                db=db, order_id=order.id, payload=OrderDispatchRequest(items=items)
            )

            return {
                "status": "success",
                "order_number": dispatched.order_number,
                "order_status": dispatched.status,
                "total_amount": float(dispatched.total_amount),
                "gl_entries_posted": [
                    "Dr 1100 Accounts Receivable / Cr 4000 Sales Revenue",
                    "Dr 5000 Cost of Goods Sold / Cr 1200 Inventory",
                ],
            }

        else:
            return {"error": f"Unknown tool name '{name}'"}

    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()
