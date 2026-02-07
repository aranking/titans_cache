"""
Inventory movement repository for inventory-related database operations.
"""
from typing import List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.inventory_movement import InventoryMovement, MovementType
from app.repositories.base import BaseRepository


class InventoryRepository(BaseRepository[InventoryMovement]):
    """Repository for InventoryMovement model operations."""
    
    def __init__(self):
        super().__init__(InventoryMovement)
    
    def get_by_product(
        self,
        db: Session,
        product_id: int,
        skip: int = 0,
        limit: int = 100
    ) -> List[InventoryMovement]:
        """
        Get movements for a specific product.
        
        Args:
            db: Database session
            product_id: Product ID
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of inventory movements
        """
        return db.query(InventoryMovement).filter(
            InventoryMovement.product_id == product_id
        ).order_by(InventoryMovement.created_at.desc()).offset(skip).limit(limit).all()
    
    def get_by_user(
        self,
        db: Session,
        user_id: int,
        skip: int = 0,
        limit: int = 100
    ) -> List[InventoryMovement]:
        """
        Get movements by a specific user.
        
        Args:
            db: Database session
            user_id: User ID
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of inventory movements
        """
        return db.query(InventoryMovement).filter(
            InventoryMovement.user_id == user_id
        ).order_by(InventoryMovement.created_at.desc()).offset(skip).limit(limit).all()
    
    def get_by_type(
        self,
        db: Session,
        movement_type: MovementType,
        skip: int = 0,
        limit: int = 100
    ) -> List[InventoryMovement]:
        """
        Get movements by type.
        
        Args:
            db: Database session
            movement_type: Type of movement
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of inventory movements
        """
        return db.query(InventoryMovement).filter(
            InventoryMovement.movement_type == movement_type
        ).order_by(InventoryMovement.created_at.desc()).offset(skip).limit(limit).all()
    
    def get_by_date_range(
        self,
        db: Session,
        start_date: datetime,
        end_date: datetime,
        skip: int = 0,
        limit: int = 100
    ) -> List[InventoryMovement]:
        """
        Get movements within a date range.
        
        Args:
            db: Database session
            start_date: Start date
            end_date: End date
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of inventory movements
        """
        return db.query(InventoryMovement).filter(
            InventoryMovement.created_at >= start_date,
            InventoryMovement.created_at <= end_date
        ).order_by(InventoryMovement.created_at.desc()).offset(skip).limit(limit).all()
    
    def get_recent(
        self,
        db: Session,
        limit: int = 10
    ) -> List[InventoryMovement]:
        """
        Get most recent movements.
        
        Args:
            db: Database session
            limit: Maximum number of records
            
        Returns:
            List of recent inventory movements
        """
        return db.query(InventoryMovement).order_by(
            InventoryMovement.created_at.desc()
        ).limit(limit).all()
    
    def get_product_stock_summary(self, db: Session, product_id: int) -> dict:
        """
        Get stock summary for a product.
        
        Args:
            db: Database session
            product_id: Product ID
            
        Returns:
            Dictionary with stock summary
        """
        total_in = db.query(func.sum(InventoryMovement.quantity)).filter(
            InventoryMovement.product_id == product_id,
            InventoryMovement.movement_type == MovementType.IN
        ).scalar() or 0
        
        total_out = db.query(func.sum(InventoryMovement.quantity)).filter(
            InventoryMovement.product_id == product_id,
            InventoryMovement.movement_type == MovementType.OUT
        ).scalar() or 0
        
        return {
            "total_in": total_in,
            "total_out": abs(total_out),
            "net_movement": total_in + total_out
        }


# Singleton instance
inventory_repository = InventoryRepository()
