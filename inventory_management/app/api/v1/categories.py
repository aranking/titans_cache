"""
Category management API endpoints.
"""
from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.category import Category, CategoryCreate, CategoryUpdate
from app.services.category_service import category_service
from app.dependencies import require_manager_or_admin, get_current_user
from app.models.user import User as UserModel

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("/", response_model=List[Category])
def get_categories(
    skip: int = 0,
    limit: int = 100,
    root_only: bool = False,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get list of categories.
    
    - **skip**: Number of records to skip (pagination)
    - **limit**: Maximum number of records to return
    - **root_only**: If True, return only root categories (no parent)
    """
    return category_service.get_categories(db, skip=skip, limit=limit, root_only=root_only)


@router.get("/{category_id}", response_model=Category)
def get_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get category by ID.
    """
    return category_service.get_category(db, category_id)


@router.get("/{category_id}/subcategories", response_model=List[Category])
def get_subcategories(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get subcategories of a category.
    """
    return category_service.get_subcategories(db, category_id)


@router.post("/", response_model=Category, status_code=status.HTTP_201_CREATED)
def create_category(
    category_data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Create a new category (manager or admin only).
    
    - **name**: Category name (unique)
    - **description**: Category description (optional)
    - **parent_id**: Parent category ID for subcategories (optional)
    """
    return category_service.create_category(db, category_data)


@router.put("/{category_id}", response_model=Category)
def update_category(
    category_id: int,
    category_data: CategoryUpdate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Update category (manager or admin only).
    """
    return category_service.update_category(db, category_id, category_data)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Delete category (manager or admin only).
    """
    category_service.delete_category(db, category_id)
    return None
