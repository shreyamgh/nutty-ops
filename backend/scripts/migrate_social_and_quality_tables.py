import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import importlib
import pkgutil
import app.models

for m in pkgutil.iter_modules(app.models.__path__):
    importlib.import_module(f"app.models.{m.name}")

from app.database.db import Base, engine

print("Creating new tables for Farmer Procurement, SHG Job-Work, and Lab Quality Records...")
Base.metadata.create_all(bind=engine)
print("Successfully synced database schema!")
