from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.db import engine, Base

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

@app.get("/")
def home():
    return {
        "message": "Nutty Ops API Running"
    }