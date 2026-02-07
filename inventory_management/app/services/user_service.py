"""
User service for handling user-related business logic.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.core.security import get_password_hash
from app.repositories.user_repository import user_repository
from app.schemas.user import UserCreate, UserUpdate, User
from app.models.user import User as UserModel


class UserService:
    """Service for user management operations."""
    
    def __init__(self):
        self.user_repo = user_repository
    
    def get_user(self, db: Session, user_id: int) -> User:
        """
        Get user by ID.
        
        Args:
            db: Database session
            user_id: User ID
            
        Returns:
            User instance
            
        Raises:
            HTTPException: If user not found
        """
        user = self.user_repo.get_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        return User.model_validate(user)
    
    def get_user_by_username(self, db: Session, username: str) -> Optional[UserModel]:
        """
        Get user by username.
        
        Args:
            db: Database session
            username: Username
            
        Returns:
            User instance or None
        """
        return self.user_repo.get_by_username(db, username)
    
    def get_users(self, db: Session, skip: int = 0, limit: int = 100) -> List[User]:
        """
        Get list of users.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records
            
        Returns:
            List of users
        """
        users = self.user_repo.get_all(db, skip=skip, limit=limit)
        return [User.model_validate(user) for user in users]
    
    def create_user(self, db: Session, user_data: UserCreate) -> User:
        """
        Create a new user.
        
        Args:
            db: Database session
            user_data: User creation data
            
        Returns:
            Created user
            
        Raises:
            HTTPException: If email or username already exists
        """
        # Check if email exists
        if self.user_repo.email_exists(db, user_data.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered"
            )
        
        # Check if username exists
        if self.user_repo.username_exists(db, user_data.username):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username already taken"
            )
        
        # Hash password and create user
        hashed_password = get_password_hash(user_data.password)
        user_dict = user_data.model_dump()
        user_dict["hashed_password"] = hashed_password
        del user_dict["password"]
        
        user = self.user_repo.create(db, user_dict)
        return User.model_validate(user)
    
    def update_user(self, db: Session, user_id: int, user_data: UserUpdate) -> User:
        """
        Update user.
        
        Args:
            db: Database session
            user_id: User ID
            user_data: User update data
            
        Returns:
            Updated user
        """
        user = self.user_repo.get_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        update_data = user_data.model_dump(exclude_unset=True)
        
        # If password is being updated, hash it
        if "password" in update_data and update_data["password"]:
            update_data["hashed_password"] = get_password_hash(update_data["password"])
            del update_data["password"]
        
        # Check email uniqueness if being updated
        if "email" in update_data and update_data["email"] != user.email:
            if self.user_repo.email_exists(db, update_data["email"]):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email already registered"
                )
        
        # Check username uniqueness if being updated
        if "username" in update_data and update_data["username"] != user.username:
            if self.user_repo.username_exists(db, update_data["username"]):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Username already taken"
                )
        
        updated_user = self.user_repo.update(db, user, update_data)
        return User.model_validate(updated_user)
    
    def delete_user(self, db: Session, user_id: int) -> bool:
        """
        Delete user.
        
        Args:
            db: Database session
            user_id: User ID
            
        Returns:
            True if deleted, False otherwise
        """
        user = self.user_repo.get_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        if user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot delete superuser"
            )
        
        return self.user_repo.delete(db, user_id)


# Singleton instance
user_service = UserService()
