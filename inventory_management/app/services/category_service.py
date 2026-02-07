"""
Category service for handling category-related business logic.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.repositories.category_repository import category_repository
from app.schemas.category import CategoryCreate, CategoryUpdate, Category


class CategoryService:
    """Service for category management operations."""
    
    def __init__(self):
        self.category_repo = category_repository
    
    def get_category(self, db: Session, category_id: int) -> Category:
        """
        Get category by ID.
        
        Args:
            db: Database session
            category_id: Category ID
            
        Returns:
            Category instance
        """
        category = self.category_repo.get_by_id(db, category_id)
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found"
            )
        return Category.model_validate(category)
    
    def get_categories(self, db: Session, skip: int = 0, limit: int = 100, root_only: bool = False) -> List[Category]:
        """
        Get list of categories.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            root_only: If True, return only root categories
            
        Returns:
            List of categories
        """
        if root_only:
            categories = self.category_repo.get_root_categories(db, skip, limit)
        else:
            categories = self.category_repo.get_all(db, skip=skip, limit=limit)
        
        return [Category.model_validate(category) for category in categories]
    
    def get_subcategories(self, db: Session, parent_id: int) -> List[Category]:
        """
        Get subcategories of a parent category.
        
        Args:
            db: Database session
            parent_id: Parent category ID
            
        Returns:
            List of subcategories
        """
        # Verify parent exists
        parent = self.category_repo.get_by_id(db, parent_id)
        if not parent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parent category not found"
            )
        
        categories = self.category_repo.get_subcategories(db, parent_id)
        return [Category.model_validate(category) for category in categories]
    
    def create_category(self, db: Session, category_data: CategoryCreate) -> Category:
        """
        Create a new category.
        
        Args:
            db: Database session
            category_data: Category creation data
            
        Returns:
            Created category
        """
        # Check if name exists
        if self.category_repo.name_exists(db, category_data.name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Category name already exists"
            )
        
        # Validate parent if provided
        if category_data.parent_id:
            parent = self.category_repo.get_by_id(db, category_data.parent_id)
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Parent category not found"
                )
        
        category = self.category_repo.create(db, category_data.model_dump())
        return Category.model_validate(category)
    
    def update_category(self, db: Session, category_id: int, category_data: CategoryUpdate) -> Category:
        """
        Update category.
        
        Args:
            db: Database session
            category_id: Category ID
            category_data: Category update data
            
        Returns:
            Updated category
        """
        category = self.category_repo.get_by_id(db, category_id)
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found"
            )
        
        update_data = category_data.model_dump(exclude_unset=True)
        
        # Check name uniqueness if being updated
        if "name" in update_data and update_data["name"] != category.name:
            if self.category_repo.name_exists(db, update_data["name"]):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Category name already exists"
                )
        
        # Validate parent if provided
        if "parent_id" in update_data and update_data["parent_id"]:
            # Prevent setting self as parent
            if update_data["parent_id"] == category_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Category cannot be its own parent"
                )
            
            parent = self.category_repo.get_by_id(db, update_data["parent_id"])
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Parent category not found"
                )
        
        updated_category = self.category_repo.update(db, category, update_data)
        return Category.model_validate(updated_category)
    
    def delete_category(self, db: Session, category_id: int) -> bool:
        """
        Delete category.
        
        Args:
            db: Database session
            category_id: Category ID
            
        Returns:
            True if deleted
        """
        category = self.category_repo.get_by_id(db, category_id)
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found"
            )
        
        # Check if category has products
        if category.products:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete category with associated products"
            )
        
        # Check if category has subcategories
        if category.subcategories:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete category with subcategories"
            )
        
        return self.category_repo.delete(db, category_id)


# Singleton instance
category_service = CategoryService()
