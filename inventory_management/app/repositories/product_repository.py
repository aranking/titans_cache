"""
Product repository for product-related database operations.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.product import Product
from app.repositories.base import BaseRepository


class ProductRepository(BaseRepository[Product]):
    """Repository for Product model operations."""
    
    def __init__(self):
        super().__init__(Product)
    
    def get_by_sku(self, db: Session, sku: str) -> Optional[Product]:
        """
        Get product by SKU.
        
        Args:
            db: Database session
            sku: Product SKU
            
        Returns:
            Product instance or None
        """
        return db.query(Product).filter(Product.sku == sku).first()
    
    def get_by_category(self, db: Session, category_id: int, skip: int = 0, limit: int = 100) -> List[Product]:
        """
        Get products by category.
        
        Args:
            db: Database session
            category_id: Category ID
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of products
        """
        return db.query(Product).filter(
            Product.category_id == category_id
        ).offset(skip).limit(limit).all()
    
    def search(self, db: Session, query: str, skip: int = 0, limit: int = 100) -> List[Product]:
        """
        Search products by name or SKU.
        
        Args:
            db: Database session
            query: Search query string
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of matching products
        """
        search_filter = or_(
            Product.name.ilike(f"%{query}%"),
            Product.sku.ilike(f"%{query}%"),
            Product.description.ilike(f"%{query}%")
        )
        return db.query(Product).filter(search_filter).offset(skip).limit(limit).all()
    
    def get_low_stock(self, db: Session, skip: int = 0, limit: int = 100) -> List[Product]:
        """
        Get products with low stock (quantity <= min_stock_level).
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of low stock products
        """
        return db.query(Product).filter(
            Product.quantity <= Product.min_stock_level
        ).offset(skip).limit(limit).all()
    
    def get_out_of_stock(self, db: Session, skip: int = 0, limit: int = 100) -> List[Product]:
        """
        Get out of stock products.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of out of stock products
        """
        return db.query(Product).filter(Product.quantity == 0).offset(skip).limit(limit).all()
    
    def sku_exists(self, db: Session, sku: str) -> bool:
        """
        Check if SKU already exists.
        
        Args:
            db: Database session
            sku: SKU to check
            
        Returns:
            True if exists, False otherwise
        """
        return db.query(Product).filter(Product.sku == sku).first() is not None


# Singleton instance
product_repository = ProductRepository()
