"""
Authentication service for handling user authentication.
"""
from datetime import timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.core.security import verify_password, create_access_token, get_password_hash
from app.repositories.user_repository import user_repository
from app.schemas.auth import Token, LoginRequest
from app.schemas.user import UserCreate, User
from app.models.user import UserRole


class AuthService:
    """Service for authentication operations."""
    
    def __init__(self):
        self.user_repo = user_repository
    
    def authenticate_user(self, db: Session, username: str, password: str):
        """
        Authenticate user with username and password.
        
        Args:
            db: Database session
            username: Username or email
            password: Plain text password
            
        Returns:
            User instance if authenticated
            
        Raises:
            HTTPException: If authentication fails
        """
        # Try to find user by username or email
        user = self.user_repo.get_by_username(db, username)
        if not user:
            user = self.user_repo.get_by_email(db, username)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is disabled",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        if not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return user
    
    def login(self, db: Session, login_data: LoginRequest) -> Token:
        """
        Login user and return access token.
        
        Args:
            db: Database session
            login_data: Login credentials
            
        Returns:
            Token response
        """
        user = self.authenticate_user(db, login_data.username, login_data.password)
        
        access_token_expires = timedelta(minutes=30)
        access_token = create_access_token(
            data={"sub": user.username, "user_id": user.id, "role": user.role.value},
            expires_delta=access_token_expires
        )
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=1800  # 30 minutes in seconds
        )
    
    def register_user(self, db: Session, user_data: UserCreate) -> User:
        """
        Register a new user.
        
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
    
    def create_initial_admin(self, db: Session) -> User:
        """
        Create initial admin user if no users exist.
        
        Args:
            db: Database session
            
        Returns:
            Created admin user or None
        """
        # Check if any users exist
        if self.user_repo.count(db) > 0:
            return None
        
        # Create default admin user
        admin_data = {
            "email": "admin@inventory.com",
            "username": "admin",
            "full_name": "System Administrator",
            "hashed_password": get_password_hash("admin123"),
            "role": UserRole.ADMIN,
            "is_active": True,
            "is_superuser": True
        }
        
        user = self.user_repo.create(db, admin_data)
        return User.model_validate(user)


# Singleton instance
auth_service = AuthService()
