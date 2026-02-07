"""
Supplier repository for supplier-related database operations.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.supplier import Supplier
from app.repositories.base import BaseRepository


class SupplierRepository(BaseRepository[Supplier]):
    """Repository for Supplier model operations."""
    
    def __init__(self):
        super().__init__(Supplier)
    
    def get_active(self, db: Session, skip: int = 0, limit: int = 100) -> List[Supplier]:
        """
        Get active suppliers.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of active suppliers
        """
        return db.query(Supplier).filter(
            Supplier.is_active == True
        ).offset(skip).limit(limit).all()
    
    def search(self, db: Session, query: str, skip: int = 0, limit: int = 100) -> List[Supplier]:
        """
        Search suppliers by name, contact person, or email.
        
        Args:
            db: Database session
            query: Search query string
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of matching suppliers
        """
        search_filter = or_(
            Supplier.name.ilike(f"%{query}%"),
            Supplier.contact_person.ilike(f"%{query}%"),
            Supplier.email.ilike(f"%{query}%")
        )
        return db.query(Supplier).filter(search_filter).offset(skip).limit(limit).all()
    
    def get_by_tax_id(self, db: Session, tax_id: str) -> Optional[Supplier]:
        """
        Get supplier by tax ID.
        
        Args:
            db: Database session
            tax_id: Tax ID
            
        Returns:
            Supplier instance or None
        """
        return db.query(Supplier).filter(Supplier.tax_id == tax_id).first()


# Singleton instance
supplier_repository = SupplierRepository()
