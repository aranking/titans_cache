"""
Pydantic schemas for Inventory Movement model.
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from decimal import Decimal

from app.models.inventory_movement import MovementType
from app.schemas.user import User
from app.schemas.product import Product


class InventoryMovementBase(BaseModel):
    """Base inventory movement schema with common attributes."""
    product_id: int
    movement_type: MovementType
    quantity: int = Field(..., description="Positive for IN, negative for OUT")
    unit_cost: Decimal = Field(default=Decimal("0"), ge=0)
    reference_number: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = None


class InventoryMovementCreate(InventoryMovementBase):
    """Schema for creating a new inventory movement."""
    pass


class InventoryMovement(InventoryMovementBase):
    """Schema for inventory movement response."""
    id: int
    user_id: int
    total_cost: Decimal
    previous_quantity: int
    new_quantity: int
    created_at: datetime
    product: Optional[Product] = None
    user: Optional[User] = None

    class Config:
        from_attributes = True


class StockAdjustmentRequest(BaseModel):
    """Schema for stock adjustment request."""
    product_id: int
    new_quantity: int = Field(..., ge=0, description="New absolute stock quantity")
    reason: str = Field(..., min_length=1, description="Reason for adjustment")
    unit_cost: Optional[Decimal] = Field(None, ge=0)


class StockTransferRequest(BaseModel):
    """Schema for stock transfer between locations (future feature)."""
    product_id: int
    quantity: int = Field(..., gt=0)
    from_location: Optional[str] = None
    to_location: Optional[str] = None
    notes: Optional[str] = None


class InventoryReport(BaseModel):
    """Schema for inventory report summary."""
    total_products: int
    total_stock_value: Decimal
    low_stock_count: int
    out_of_stock_count: int
    recent_movements: list[InventoryMovement] = []
