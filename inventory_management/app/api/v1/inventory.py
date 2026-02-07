"""
Inventory management API endpoints.
"""
from typing import List, Optional
from decimal import Decimal
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.inventory import (
    InventoryMovement, 
    InventoryMovementCreate,
    StockAdjustmentRequest
)
from app.services.inventory_service import inventory_service
from app.dependencies import require_manager_or_admin, get_current_user
from app.models.user import User as UserModel

router = APIRouter(prefix="/inventory", tags=["Inventory"])


@router.get("/movements", response_model=List[InventoryMovement])
def get_movements(
    skip: int = 0,
    limit: int = 100,
    product_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get inventory movements.
    
    - **skip**: Number of records to skip (pagination)
    - **limit**: Maximum number of records to return
    - **product_id**: Filter by product ID (optional)
    """
    return inventory_service.get_movements(db, skip=skip, limit=limit, product_id=product_id)


@router.get("/movements/recent", response_model=List[InventoryMovement])
def get_recent_movements(
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get recent inventory movements.
    
    - **limit**: Number of recent movements to return
    """
    return inventory_service.get_recent_movements(db, limit=limit)


@router.get("/movements/{movement_id}", response_model=InventoryMovement)
def get_movement(
    movement_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get inventory movement by ID.
    """
    return inventory_service.get_movement(db, movement_id)


@router.post("/stock-in", response_model=InventoryMovement)
def add_stock(
    product_id: int,
    quantity: int,
    unit_cost: Optional[Decimal] = None,
    reference_number: Optional[str] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Add stock to a product (manager or admin only).
    
    - **product_id**: Product ID
    - **quantity**: Quantity to add
    - **unit_cost**: Cost per unit (optional, uses product cost if not provided)
    - **reference_number**: Invoice or reference number (optional)
    - **notes**: Additional notes (optional)
    """
    return inventory_service.add_stock(
        db=db,
        product_id=product_id,
        quantity=quantity,
        user_id=current_user.id,
        unit_cost=unit_cost,
        reference_number=reference_number,
        notes=notes
    )


@router.post("/stock-out", response_model=InventoryMovement)
def remove_stock(
    product_id: int,
    quantity: int,
    reference_number: Optional[str] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Remove stock from a product (manager or admin only).
    
    - **product_id**: Product ID
    - **quantity**: Quantity to remove
    - **reference_number**: Order or reference number (optional)
    - **notes**: Additional notes (optional)
    """
    return inventory_service.remove_stock(
        db=db,
        product_id=product_id,
        quantity=quantity,
        user_id=current_user.id,
        reference_number=reference_number,
        notes=notes
    )


@router.post("/adjust", response_model=InventoryMovement)
def adjust_stock(
    adjustment_data: StockAdjustmentRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Adjust stock to a specific quantity (manager or admin only).
    
    - **product_id**: Product ID
    - **new_quantity**: New absolute stock quantity
    - **reason**: Reason for adjustment
    - **unit_cost**: Cost per unit (optional)
    """
    return inventory_service.adjust_stock(db, adjustment_data, current_user.id)


@router.get("/report/summary")
def get_inventory_report(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_manager_or_admin)
):
    """
    Get inventory summary report (manager or admin only).
    
    Returns:
    - Total products count
    - Total stock value
    - Low stock products count
    - Out of stock products count
    - Recent movements
    """
    return inventory_service.get_inventory_report(db)


@router.get("/product/{product_id}/summary")
def get_product_stock_summary(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """
    Get stock summary for a specific product.
    
    Returns:
    - Current quantity
    - Total stock value
    - Total IN movements
    - Total OUT movements
    - Net movement
    """
    return inventory_service.get_product_stock_summary(db, product_id)
