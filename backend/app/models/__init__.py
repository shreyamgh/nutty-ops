import importlib
import os
import pkgutil

# Dynamically import all model files in this directory to ensure all SQLAlchemy relationships resolve
_models_dir = os.path.dirname(__file__)
for _, _module_name, _ in pkgutil.iter_modules([_models_dir]):
    if not _module_name.startswith("__"):
        importlib.import_module(f"app.models.{_module_name}")
