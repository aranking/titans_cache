"""
Supplier management API endpoints.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.supplier import Supplier, SupplierCreate, SupplierUpdate
from app.services.supplier_service import supplier_service
from app.dependencies import require_manager_or_admin, get_current_user
from app.models.user import User as UserModel

router = APIRouter(prefix="/suppliers", tags=["Suppliers"])


@router.get("/", response_model=List[Supplier])
def get_suppliers(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = False,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get list of suppliers.
    
    - **skip**: Number of records to skip (pagination)
    - **limit**: Maximum number of records to return
    - **active_only**: If True, return only active suppliers
    """
    return supplier_service.get_suppliers(db, skip=skip, limit=limit, active_only=active_only)


@router.get("/search", response_model=List[Supplier])
def search_suppliers(
    query: str,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Search suppliers by name, contact person, or email.
    
    - **query**: Search query string
    """
    return supplier_service.search_suppliers(db, query, skip=skip, limit=limit)


@router.get("/{supplier_id}", response_model=Supplier)
def get_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get supplier by ID.
    """
    return supplier_service.get_supplier(db, supplier_id)


@router.post("/", response_model=Supplier, status_code=status.HTTP_201_CREATED)
def create_supplier(
    supplier_data: SupplierCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Create a new supplier (manager or admin only).
    
    - **name**: Supplier name
    - **contact_person**: Contact person name (optional)
    - **email**: Email address (optional)
    - **phone**: Phone number (optional)
    - **address**: Physical address (optional)
    - **tax_id**: Tax identification number (optional)
    - **notes**: Additional notes (optional)
    """
    return supplier_service.create_supplier(db, supplier_data)


@router.put("/{supplier_id}", response_model=Supplier)
def update_supplier(
    supplier_id: int,
    supplier_data: SupplierUpdate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Update supplier (manager or admin only).
    """
    return supplier_service.update_supplier(db, supplier_id, supplier_data)


@router.delete("/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Delete supplier (manager or admin only).
    """
    supplier_service.delete_supplier(db, supplier_id)
    return None
