"""
Supplier service for handling supplier-related business logic.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.repositories.supplier_repository import supplier_repository
from app.schemas.supplier import SupplierCreate, SupplierUpdate, Supplier


class SupplierService:
    """Service for supplier management operations."""
    
    def __init__(self):
        self.supplier_repo = supplier_repository
    
    def get_supplier(self, db: Session, supplier_id: int) -> Supplier:
        """
        Get supplier by ID.
        
        Args:
            db: Database session
            supplier_id: Supplier ID
            
        Returns:
            Supplier instance
        """
        supplier = self.supplier_repo.get_by_id(db, supplier_id)
        if not supplier:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Supplier not found"
            )
        return Supplier.model_validate(supplier)
    
    def get_suppliers(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        active_only: bool = False
    ) -> List[Supplier]:
        """
        Get list of suppliers.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            active_only: If True, return only active suppliers
            
        Returns:
            List of suppliers
        """
        if active_only:
            suppliers = self.supplier_repo.get_active(db, skip, limit)
        else:
            suppliers = self.supplier_repo.get_all(db, skip=skip, limit=limit)
        
        return [Supplier.model_validate(supplier) for supplier in suppliers]
    
    def search_suppliers(self, db: Session, query: str, skip: int = 0, limit: int = 100) -> List[Supplier]:
        """
        Search suppliers.
        
        Args:
            db: Database session
            query: Search query
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of matching suppliers
        """
        suppliers = self.supplier_repo.search(db, query, skip, limit)
        return [Supplier.model_validate(supplier) for supplier in suppliers]
    
    def create_supplier(self, db: Session, supplier_data: SupplierCreate) -> Supplier:
        """
        Create a new supplier.
        
        Args:
            db: Database session
            supplier_data: Supplier creation data
            
        Returns:
            Created supplier
        """
        supplier = self.supplier_repo.create(db, supplier_data.model_dump())
        return Supplier.model_validate(supplier)
    
    def update_supplier(self, db: Session, supplier_id: int, supplier_data: SupplierUpdate) -> Supplier:
        """
        Update supplier.
        
        Args:
            db: Database session
            supplier_id: Supplier ID
            supplier_data: Supplier update data
            
        Returns:
            Updated supplier
        """
        supplier = self.supplier_repo.get_by_id(db, supplier_id)
        if not supplier:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Supplier not found"
            )
        
        update_data = supplier_data.model_dump(exclude_unset=True)
        updated_supplier = self.supplier_repo.update(db, supplier, update_data)
        return Supplier.model_validate(updated_supplier)
    
    def delete_supplier(self, db: Session, supplier_id: int) -> bool:
        """
        Delete supplier.
        
        Args:
            db: Database session
            supplier_id: Supplier ID
            
        Returns:
            True if deleted
        """
        supplier = self.supplier_repo.get_by_id(db, supplier_id)
        if not supplier:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Supplier not found"
            )
        
        # Check if supplier has products
        if supplier.products:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete supplier with associated products"
            )
        
        return self.supplier_repo.delete(db, supplier_id)


# Singleton instance
supplier_service = SupplierService()
