from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.models.purchase_order import PurchaseOrder
from app.models.purchase_order_item import PurchaseOrderItem
from app.models.goods_receipt import GoodsReceipt
from app.models.goods_receipt_item import GoodsReceiptItem
from app.models.bom import BillOfMaterials
from app.models.bom_item import BillOfMaterialsItem
from app.models.customer_ledger import CustomerLedger
from app.models.customer_payment import CustomerPayment

from app.database.db import engine, Base

from app.models.customer_ledger import CustomerLedger
from app.models.customer_payment import CustomerPayment

from app.models.product import Product
from app.models.retailer import Retailer
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.inventory_movement import InventoryMovement
from app.models.user import User
from app.models.warehouse import Warehouse
from app.models.inventory import Inventory
from app.models.production_batch import ProductionBatch
from app.models.production_batch_material import ProductionBatchMaterial
from app.models.inventory_batch import InventoryBatch
from app.models.order_batch_allocation import OrderBatchAllocation
from app.models.sales_rep import SalesRep
from app.models.retail_visit import RetailVisit
from app.routes.retail_analytics_routes import router as retail_analytics_router
from app.routes.manufacturing_analytics_routes import router as manufacturing_analytics_router
from app.models.notification import Notification
from app.routes import supplier_routes
from app.models.supplier import Supplier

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
from app.routes.order_batch_routes import (
    router as order_batch_router
)
from app.routes.sales_rep_routes import router as sales_rep_router
from app.routes.retail_visit_routes import router as retail_visit_router
from app.routes import notifications
from app.routes.purchase_order_routes import (
    router as purchase_order_router,
)

from app.routes.goods_receipt_routes import (
    router as goods_receipt_router,
)
from app.routes.bom_routes import router as bom_router
from app.routes.smart_manufacturing_routes import (
    router as smart_manufacturing_router,
)

from app.routes.customer_receivable_routes import (
    router as customer_receivable_router,
)




Base.metadata.create_all(bind=engine)

app = FastAPI(title="Nutty Ops API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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

@app.get("/")
def home():
    return {
        "message": "Nutty Ops API Running"
    }