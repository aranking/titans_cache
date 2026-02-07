"""
Pydantic schemas for Product model.
"""
from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional
from decimal import Decimal

from app.schemas.category import Category
from app.schemas.supplier import Supplier


class ProductBase(BaseModel):
    """Base product schema with common attributes."""
    sku: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    category_id: Optional[int] = None
    supplier_id: Optional[int] = None
    cost_price: Decimal = Field(default=Decimal("0"), ge=0)
    selling_price: Decimal = Field(default=Decimal("0"), ge=0)
    quantity: int = Field(default=0, ge=0)
    min_stock_level: int = Field(default=0, ge=0)
    max_stock_level: int = Field(default=0, ge=0)
    unit_of_measure: str = Field(default="units", max_length=50)
    is_active: bool = True


class ProductCreate(ProductBase):
    """Schema for creating a new product."""
    pass


class ProductUpdate(BaseModel):
    """Schema for updating a product."""
    sku: Optional[str] = Field(None, min_length=1, max_length=50)
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    category_id: Optional[int] = None
    supplier_id: Optional[int] = None
    cost_price: Optional[Decimal] = Field(None, ge=0)
    selling_price: Optional[Decimal] = Field(None, ge=0)
    min_stock_level: Optional[int] = Field(None, ge=0)
    max_stock_level: Optional[int] = Field(None, ge=0)
    unit_of_measure: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None


class Product(ProductBase):
    """Schema for product response."""
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    category: Optional[Category] = None
    supplier: Optional[Supplier] = None

    class Config:
        from_attributes = True


class ProductWithStock(Product):
    """Schema for product with stock status information."""
    is_low_stock: bool = False
    stock_value: Decimal = Decimal("0")

    @validator("stock_value", pre=True, always=True)
    def calculate_stock_value(cls, v, values):
        """Calculate total stock value."""
        quantity = values.get("quantity", 0)
        cost_price = values.get("cost_price", Decimal("0"))
        return Decimal(quantity) * cost_price

    class Config:
        from_attributes = True


class ProductStockUpdate(BaseModel):
    """Schema for updating product stock quantity."""
    quantity: int = Field(..., description="New stock quantity")
    reason: Optional[str] = Field(None, description="Reason for stock update")
