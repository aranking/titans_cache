"""
Inventory movement model for tracking stock changes.
"""
from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Text, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class MovementType(str, enum.Enum):
    """Type of inventory movement."""
    IN = "in"           # Stock entry
    OUT = "out"         # Stock exit
    ADJUSTMENT = "adjustment"  # Stock adjustment
    TRANSFER = "transfer"      # Stock transfer


class InventoryMovement(Base):
    """Inventory movement model for tracking stock changes."""
    
    __tablename__ = "inventory_movements"
    
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Movement details
    movement_type = Column(Enum(MovementType), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_cost = Column(Numeric(10, 2), default=0)
    total_cost = Column(Numeric(10, 2), default=0)
    
    # Reference information
    reference_number = Column(String(100))  # Invoice, order number, etc.
    notes = Column(Text)
    
    # Previous and new stock levels for audit
    previous_quantity = Column(Integer, nullable=False)
    new_quantity = Column(Integer, nullable=False)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    product = relationship("Product", back_populates="movements")
    user = relationship("User", back_populates="movements")
    
    def __repr__(self) -> str:
        return f"<InventoryMovement(id={self.id}, product_id={self.product_id}, type={self.movement_type})>"
