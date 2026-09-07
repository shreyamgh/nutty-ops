from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware

from app.database.db import engine, Base

# Import models to ensure all mappers are configured
import app.models
import pkgutil, importlib
for m in pkgutil.iter_modules(app.models.__path__):
    importlib.import_module(f"app.models.{m.name}")

# Import Routers
from app.routes.product_routes import router as product_router
from app.routes.retailer_routes import router as retailer_router
from app.routes.order_routes import router as order_router
from app.routes.dashboard_routes import router as dashboard_router
from app.routes.inventory_movement_routes import router as inventory_movement_router
from app.routes.analytics_routes import router as analytics_router
from app.routes.auth_routes import router as auth_router
from app.routes.warehouse_routes import router as warehouse_router
from app.routes.inventory_routes import router as inventory_router
from app.routes.production_routes import router as production_router
from app.routes.inventory_batch_routes import router as inventory_batch_router
from app.routes.order_batch_routes import router as order_batch_router
from app.routes.sales_rep_routes import router as sales_rep_router
from app.routes.retail_visit_routes import router as retail_visit_router
from app.routes.retail_analytics_routes import router as retail_analytics_router
from app.routes.manufacturing_analytics_routes import router as manufacturing_analytics_router
from app.routes import notifications
from app.routes import supplier_routes
from app.routes.purchase_order_routes import router as purchase_order_router
from app.routes.goods_receipt_routes import router as goods_receipt_router
from app.routes.bom_routes import router as bom_router
from app.routes.smart_manufacturing_routes import router as smart_manufacturing_router
from app.routes.customer_receivable_routes import router as customer_receivable_router
from app.routes.supplier_payable_routes import router as supplier_payable_router
from app.routes.journal_routes import router as journal_router
from app.routes.financial_report_routes import router as financial_report_router
from app.routes.farmer_routes import router as farmer_router
from app.routes.shg_routes import router as shg_router
from app.routes.quality_routes import router as quality_router
from app.routes.mcp_routes import router as mcp_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Nutty Ops API — Enterprise & MCP Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core ERP Routers
app.include_router(product_router)
app.include_router(retailer_router)
app.include_router(order_router)
app.include_router(dashboard_router)
app.include_router(inventory_movement_router)
app.include_router(analytics_router)
app.include_router(auth_router)
app.include_router(warehouse_router)
app.include_router(inventory_router)
app.include_router(production_router)
app.include_router(inventory_batch_router)
app.include_router(order_batch_router)
app.include_router(sales_rep_router)
app.include_router(retail_visit_router)
app.include_router(retail_analytics_router)
app.include_router(manufacturing_analytics_router)
app.include_router(notifications.router)
app.include_router(supplier_routes.router)
app.include_router(purchase_order_router)
app.include_router(goods_receipt_router)
app.include_router(bom_router)
app.include_router(smart_manufacturing_router)
app.include_router(customer_receivable_router)
app.include_router(supplier_payable_router)
app.include_router(journal_router)
app.include_router(financial_report_router)

# Social & Traceability Routers
app.include_router(farmer_router)
app.include_router(shg_router)
app.include_router(quality_router)

# Model Context Protocol (MCP) & AI Copilot Router
app.include_router(mcp_router)


@app.get("/")
def home():
    return {
        "message": "Nutty Ops Enterprise API Running",
        "mcp_support": "Model Context Protocol 2024-11-05 enabled at /mcp",
    }
