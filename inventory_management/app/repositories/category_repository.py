"""
Category repository for category-related database operations.
"""
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.category import Category
from app.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    """Repository for Category model operations."""
    
    def __init__(self):
        super().__init__(Category)
    
    def get_by_name(self, db: Session, name: str) -> Optional[Category]:
        """
        Get category by name.
        
        Args:
            db: Database session
            name: Category name
            
        Returns:
            Category instance or None
        """
        return db.query(Category).filter(Category.name == name).first()
    
    def get_root_categories(self, db: Session, skip: int = 0, limit: int = 100) -> List[Category]:
        """
        Get root categories (categories without parent).
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of root categories
        """
        return db.query(Category).filter(
            Category.parent_id.is_(None)
        ).offset(skip).limit(limit).all()
    
    def get_subcategories(self, db: Session, parent_id: int) -> List[Category]:
        """
        Get subcategories of a parent category.
        
        Args:
            db: Database session
            parent_id: Parent category ID
            
        Returns:
            List of subcategories
        """
        return db.query(Category).filter(Category.parent_id == parent_id).all()
    
    def name_exists(self, db: Session, name: str) -> bool:
        """
        Check if category name already exists.
        
        Args:
            db: Database session
            name: Name to check
            
        Returns:
            True if exists, False otherwise
        """
        return db.query(Category).filter(Category.name == name).first() is not None


# Singleton instance
category_repository = CategoryRepository()
