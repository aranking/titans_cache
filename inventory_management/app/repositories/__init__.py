# Repositories module - Data access layer
from app.repositories.base import BaseRepository
from app.repositories.user_repository import UserRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.supplier_repository import SupplierRepository
from app.repositories.inventory_repository import InventoryRepository

__all__ = [
    "BaseRepository",
    "UserRepository",
    "ProductRepository",
    "CategoryRepository",
    "SupplierRepository",
    "InventoryRepository"
]
