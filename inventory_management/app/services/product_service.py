"""
Product service for handling product-related business logic.
"""
from typing import List, Optional
from decimal import Decimal
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.repositories.product_repository import product_repository
from app.repositories.category_repository import category_repository
from app.repositories.supplier_repository import supplier_repository
from app.repositories.inventory_repository import inventory_repository
from app.schemas.product import ProductCreate, ProductUpdate, Product, ProductWithStock
from app.models.inventory_movement import MovementType


class ProductService:
    """Service for product management operations."""
    
    def __init__(self):
        self.product_repo = product_repository
        self.category_repo = category_repository
        self.supplier_repo = supplier_repository
        self.inventory_repo = inventory_repository
    
    def get_product(self, db: Session, product_id: int) -> Product:
        """
        Get product by ID.
        
        Args:
            db: Database session
            product_id: Product ID
            
        Returns:
            Product instance
        """
        product = self.product_repo.get_by_id(db, product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )
        return Product.model_validate(product)
    
    def get_product_by_sku(self, db: Session, sku: str) -> Optional[Product]:
        """
        Get product by SKU.
        
        Args:
            db: Database session
            sku: Product SKU
            
        Returns:
            Product instance or None
        """
        product = self.product_repo.get_by_sku(db, sku)
        if not product:
            return None
        return Product.model_validate(product)
    
    def get_products(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        category_id: Optional[int] = None
    ) -> List[Product]:
        """
        Get list of products.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            category_id: Optional category filter
            
        Returns:
            List of products
        """
        if category_id:
            products = self.product_repo.get_by_category(db, category_id, skip, limit)
        else:
            products = self.product_repo.get_all(db, skip=skip, limit=limit)
        
        return [Product.model_validate(product) for product in products]
    
    def search_products(self, db: Session, query: str, skip: int = 0, limit: int = 100) -> List[Product]:
        """
        Search products.
        
        Args:
            db: Database session
            query: Search query
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of matching products
        """
        products = self.product_repo.search(db, query, skip, limit)
        return [Product.model_validate(product) for product in products]
    
    def create_product(self, db: Session, product_data: ProductCreate) -> Product:
        """
        Create a new product.
        
        Args:
            db: Database session
            product_data: Product creation data
            
        Returns:
            Created product
        """
        # Check if SKU exists
        if self.product_repo.sku_exists(db, product_data.sku):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="SKU already exists"
            )
        
        # Validate category if provided
        if product_data.category_id:
            category = self.category_repo.get_by_id(db, product_data.category_id)
            if not category:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Category not found"
                )
        
        # Validate supplier if provided
        if product_data.supplier_id:
            supplier = self.supplier_repo.get_by_id(db, product_data.supplier_id)
            if not supplier:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Supplier not found"
                )
        
        product = self.product_repo.create(db, product_data.model_dump())
        return Product.model_validate(product)
    
    def update_product(self, db: Session, product_id: int, product_data: ProductUpdate) -> Product:
        """
        Update product.
        
        Args:
            db: Database session
            product_id: Product ID
            product_data: Product update data
            
        Returns:
            Updated product
        """
        product = self.product_repo.get_by_id(db, product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )
        
        update_data = product_data.model_dump(exclude_unset=True)
        
        # Check SKU uniqueness if being updated
        if "sku" in update_data and update_data["sku"] != product.sku:
            if self.product_repo.sku_exists(db, update_data["sku"]):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="SKU already exists"
                )
        
        # Validate category if provided
        if "category_id" in update_data and update_data["category_id"]:
            category = self.category_repo.get_by_id(db, update_data["category_id"])
            if not category:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Category not found"
                )
        
        # Validate supplier if provided
        if "supplier_id" in update_data and update_data["supplier_id"]:
            supplier = self.supplier_repo.get_by_id(db, update_data["supplier_id"])
            if not supplier:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Supplier not found"
                )
        
        updated_product = self.product_repo.update(db, product, update_data)
        return Product.model_validate(updated_product)
    
    def delete_product(self, db: Session, product_id: int) -> bool:
        """
        Delete product.
        
        Args:
            db: Database session
            product_id: Product ID
            
        Returns:
            True if deleted
        """
        product = self.product_repo.get_by_id(db, product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )
        
        return self.product_repo.delete(db, product_id)
    
    def get_low_stock_products(self, db: Session, skip: int = 0, limit: int = 100) -> List[ProductWithStock]:
        """
        Get products with low stock.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of low stock products
        """
        products = self.product_repo.get_low_stock(db, skip, limit)
        return [ProductWithStock.model_validate(product) for product in products]
    
    def get_out_of_stock_products(self, db: Session, skip: int = 0, limit: int = 100) -> List[ProductWithStock]:
        """
        Get out of stock products.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of out of stock products
        """
        products = self.product_repo.get_out_of_stock(db, skip, limit)
        return [ProductWithStock.model_validate(product) for product in products]
    
    def get_product_stock_value(self, db: Session, product_id: int) -> Decimal:
        """
        Calculate stock value for a product.
        
        Args:
            db: Database session
            product_id: Product ID
            
        Returns:
            Stock value
        """
        product = self.product_repo.get_by_id(db, product_id)
        if not product:
            return Decimal("0")
        
        return Decimal(product.quantity) * product.cost_price


# Singleton instance
product_service = ProductService()
