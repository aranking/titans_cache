"""
User repository for user-related database operations.
"""
from typing import Optional
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository for User model operations."""
    
    def __init__(self):
        super().__init__(User)
    
    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        """
        Get user by email address.
        
        Args:
            db: Database session
            email: User email
            
        Returns:
            User instance or None
        """
        return db.query(User).filter(User.email == email).first()
    
    def get_by_username(self, db: Session, username: str) -> Optional[User]:
        """
        Get user by username.
        
        Args:
            db: Database session
            username: Username
            
        Returns:
            User instance or None
        """
        return db.query(User).filter(User.username == username).first()
    
    def get_active_users(self, db: Session, skip: int = 0, limit: int = 100):
        """
        Get only active users.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of active users
        """
        return db.query(User).filter(User.is_active == True).offset(skip).limit(limit).all()
    
    def email_exists(self, db: Session, email: str) -> bool:
        """
        Check if email already exists.
        
        Args:
            db: Database session
            email: Email to check
            
        Returns:
            True if exists, False otherwise
        """
        return db.query(User).filter(User.email == email).first() is not None
    
    def username_exists(self, db: Session, username: str) -> bool:
        """
        Check if username already exists.
        
        Args:
            db: Database session
            username: Username to check
            
        Returns:
            True if exists, False otherwise
        """
        return db.query(User).filter(User.username == username).first() is not None


# Singleton instance
user_repository = UserRepository()
