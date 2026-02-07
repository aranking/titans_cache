"""
Product management API endpoints.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.product import Product, ProductCreate, ProductUpdate, ProductWithStock
from app.services.product_service import product_service
from app.dependencies import require_manager_or_admin, get_current_user
from app.models.user import User as UserModel

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("/", response_model=List[Product])
def get_products(
    skip: int = 0,
    limit: int = 100,
    category_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get list of products.
    
    - **skip**: Number of records to skip (pagination)
    - **limit**: Maximum number of records to return
    - **category_id**: Filter by category ID (optional)
    """
    return product_service.get_products(db, skip=skip, limit=limit, category_id=category_id)


@router.get("/search", response_model=List[Product])
def search_products(
    query: str,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Search products by name, SKU, or description.
    
    - **query**: Search query string
    """
    return product_service.search_products(db, query, skip=skip, limit=limit)


@router.get("/low-stock", response_model=List[ProductWithStock])
def get_low_stock_products(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Get products with low stock (manager or admin only).
    """
    return product_service.get_low_stock_products(db, skip=skip, limit=limit)


@router.get("/out-of-stock", response_model=List[ProductWithStock])
def get_out_of_stock_products(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Get out of stock products (manager or admin only).
    """
    return product_service.get_out_of_stock_products(db, skip=skip, limit=limit)


@router.get("/{product_id}", response_model=Product)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get product by ID.
    """
    return product_service.get_product(db, product_id)


@router.post("/", response_model=Product, status_code=status.HTTP_201_CREATED)
def create_product(
    product_data: ProductCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Create a new product (manager or admin only).
    
    - **sku**: Unique product code
    - **name**: Product name
    - **description**: Product description (optional)
    - **category_id**: Category ID (optional)
    - **supplier_id**: Supplier ID (optional)
    - **cost_price**: Purchase cost
    - **selling_price**: Selling price
    - **quantity**: Initial stock quantity
    - **min_stock_level**: Minimum stock alert level
    - **max_stock_level**: Maximum stock capacity
    """
    return product_service.create_product(db, product_data)


@router.put("/{product_id}", response_model=Product)
def update_product(
    product_id: int,
    product_data: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Update product (manager or admin only).
    """
    return product_service.update_product(db, product_id, product_data)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Delete product (manager or admin only).
    """
    product_service.delete_product(db, product_id)
    return None
