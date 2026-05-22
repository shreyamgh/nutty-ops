from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.db import engine, Base

from app.models.product import Product
from app.models.retailer import Retailer
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.inventory_movement import InventoryMovement
from app.models.user import User

from app.routes.product_routes import router as product_router
from app.routes.retailer_routes import router as retailer_router
from app.routes.order_routes import router as order_router
from app.routes.dashboard_routes import router as dashboard_router
from app.routes.inventory_movement_routes import router as inventory_movement_router
from app.routes.analytics_routes import router as analytics_router
from app.routes.auth_routes import router as auth_router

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


@app.get("/")
def home():
    return {
        "message": "Nutty Ops API Running"
    }