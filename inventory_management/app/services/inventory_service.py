"""
Inventory service for handling inventory movement and stock management.
"""
from typing import List, Optional
from decimal import Decimal
from datetime import datetime
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.repositories.inventory_repository import inventory_repository
from app.repositories.product_repository import product_repository
from app.schemas.inventory import (
    InventoryMovementCreate, 
    InventoryMovement,
    StockAdjustmentRequest
)
from app.models.inventory_movement import MovementType


class InventoryService:
    """Service for inventory management operations."""
    
    def __init__(self):
        self.inventory_repo = inventory_repository
        self.product_repo = product_repository
    
    def get_movement(self, db: Session, movement_id: int) -> InventoryMovement:
        """
        Get inventory movement by ID.
        
        Args:
            db: Database session
            movement_id: Movement ID
            
        Returns:
            Inventory movement instance
        """
        movement = self.inventory_repo.get_by_id(db, movement_id)
        if not movement:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory movement not found"
            )
        return InventoryMovement.model_validate(movement)
    
    def get_movements(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        product_id: Optional[int] = None
    ) -> List[InventoryMovement]:
        """
        Get list of inventory movements.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            product_id: Optional product filter
            
        Returns:
            List of inventory movements
        """
        if product_id:
            movements = self.inventory_repo.get_by_product(db, product_id, skip, limit)
        else:
            movements = self.inventory_repo.get_all(db, skip=skip, limit=limit, order_by="-created_at")
        
        return [InventoryMovement.model_validate(movement) for movement in movements]
    
    def get_recent_movements(self, db: Session, limit: int = 10) -> List[InventoryMovement]:
        """
        Get recent inventory movements.
        
        Args:
            db: Database session
            limit: Maximum number of records
            
        Returns:
            List of recent movements
        """
        movements = self.inventory_repo.get_recent(db, limit)
        return [InventoryMovement.model_validate(movement) for movement in movements]
    
    def add_stock(
        self,
        db: Session,
        product_id: int,
        quantity: int,
        user_id: int,
        unit_cost: Optional[Decimal] = None,
        reference_number: Optional[str] = None,
        notes: Optional[str] = None
    ) -> InventoryMovement:
        """
        Add stock to a product (IN movement).
        
        Args:
            db: Database session
            product_id: Product ID
            quantity: Quantity to add
            user_id: User performing the operation
            unit_cost: Cost per unit
            reference_number: Reference number (invoice, etc.)
            notes: Additional notes
            
        Returns:
            Created inventory movement
        """
        if quantity <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Quantity must be positive for stock entry"
            )
        
        product = self.product_repo.get_by_id(db, product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )
        
        previous_quantity = product.quantity
        new_quantity = previous_quantity + quantity
        
        # Update product quantity
        product.quantity = new_quantity
        
        # Calculate costs
        actual_unit_cost = unit_cost or product.cost_price
        total_cost = Decimal(quantity) * actual_unit_cost
        
        # Create movement record
        movement_data = {
            "product_id": product_id,
            "user_id": user_id,
            "movement_type": MovementType.IN,
            "quantity": quantity,
            "unit_cost": actual_unit_cost,
            "total_cost": total_cost,
            "reference_number": reference_number,
            "notes": notes,
            "previous_quantity": previous_quantity,
            "new_quantity": new_quantity
        }
        
        movement = self.inventory_repo.create(db, movement_data)
        return InventoryMovement.model_validate(movement)
    
    def remove_stock(
        self,
        db: Session,
        product_id: int,
        quantity: int,
        user_id: int,
        reference_number: Optional[str] = None,
        notes: Optional[str] = None
    ) -> InventoryMovement:
        """
        Remove stock from a product (OUT movement).
        
        Args:
            db: Database session
            product_id: Product ID
            quantity: Quantity to remove
            user_id: User performing the operation
            reference_number: Reference number (order, etc.)
            notes: Additional notes
            
        Returns:
            Created inventory movement
        """
        if quantity <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Quantity must be positive for stock exit"
            )
        
        product = self.product_repo.get_by_id(db, product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )
        
        # Check if sufficient stock
        if product.quantity < quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock. Available: {product.quantity}, Requested: {quantity}"
            )
        
        previous_quantity = product.quantity
        new_quantity = previous_quantity - quantity
        
        # Update product quantity
        product.quantity = new_quantity
        
        # Calculate costs
        unit_cost = product.cost_price
        total_cost = Decimal(quantity) * unit_cost
        
        # Create movement record
        movement_data = {
            "product_id": product_id,
            "user_id": user_id,
            "movement_type": MovementType.OUT,
            "quantity": -quantity,  # Negative for OUT
            "unit_cost": unit_cost,
            "total_cost": total_cost,
            "reference_number": reference_number,
            "notes": notes,
            "previous_quantity": previous_quantity,
            "new_quantity": new_quantity
        }
        
        movement = self.inventory_repo.create(db, movement_data)
        return InventoryMovement.model_validate(movement)
    
    def adjust_stock(
        self,
        db: Session,
        adjustment_data: StockAdjustmentRequest,
        user_id: int
    ) -> InventoryMovement:
        """
        Adjust stock to a specific quantity.
        
        Args:
            db: Database session
            adjustment_data: Adjustment request data
            user_id: User performing the operation
            
        Returns:
            Created inventory movement
        """
        product = self.product_repo.get_by_id(db, adjustment_data.product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )
        
        previous_quantity = product.quantity
        new_quantity = adjustment_data.new_quantity
        
        if new_quantity == previous_quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New quantity is the same as current quantity"
            )
        
        # Determine movement type
        if new_quantity > previous_quantity:
            movement_type = MovementType.ADJUSTMENT
            quantity_diff = new_quantity - previous_quantity
            unit_cost = adjustment_data.unit_cost or product.cost_price
        else:
            movement_type = MovementType.ADJUSTMENT
            quantity_diff = previous_quantity - new_quantity
            unit_cost = product.cost_price
        
        # Update product quantity
        product.quantity = new_quantity
        
        # Calculate costs
        total_cost = Decimal(quantity_diff) * unit_cost
        
        # Create movement record
        movement_data = {
            "product_id": adjustment_data.product_id,
            "user_id": user_id,
            "movement_type": movement_type,
            "quantity": new_quantity - previous_quantity,
            "unit_cost": unit_cost,
            "total_cost": total_cost,
            "reference_number": None,
            "notes": f"Stock adjustment: {adjustment_data.reason}",
            "previous_quantity": previous_quantity,
            "new_quantity": new_quantity
        }
        
        movement = self.inventory_repo.create(db, movement_data)
        return InventoryMovement.model_validate(movement)
    
    def get_product_stock_summary(self, db: Session, product_id: int) -> dict:
        """
        Get stock summary for a product.
        
        Args:
            db: Database session
            product_id: Product ID
            
        Returns:
            Stock summary dictionary
        """
        product = self.product_repo.get_by_id(db, product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )
        
        summary = self.inventory_repo.get_product_stock_summary(db, product_id)
        summary["current_quantity"] = product.quantity
        summary["stock_value"] = Decimal(product.quantity) * product.cost_price
        
        return summary
    
    def get_inventory_report(self, db: Session) -> dict:
        """
        Get inventory summary report.
        
        Args:
            db: Database session
            
        Returns:
            Inventory report dictionary
        """
        total_products = self.product_repo.count(db)
        low_stock_products = len(self.product_repo.get_low_stock(db))
        out_of_stock_products = len(self.product_repo.get_out_of_stock(db))
        
        # Calculate total stock value
        products = self.product_repo.get_all(db)
        total_stock_value = sum(
            Decimal(p.quantity) * p.cost_price for p in products
        )
        
        recent_movements = self.get_recent_movements(db, limit=10)
        
        return {
            "total_products": total_products,
            "total_stock_value": total_stock_value,
            "low_stock_count": low_stock_products,
            "out_of_stock_count": out_of_stock_products,
            "recent_movements": recent_movements
        }


# Singleton instance
inventory_service = InventoryService()
