"""
Authentication API endpoints.
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.auth import Token, LoginRequest
from app.schemas.user import UserCreate, User
from app.services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=Token)
def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Authenticate user and return access token.
    
    - **username**: Username or email
    - **password**: User password
    """
    return auth_service.login(db, login_data)


@router.post("/register", response_model=User, status_code=status.HTTP_201_CREATED)
def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    """
    Register a new user account.
    
    - **email**: Valid email address
    - **username**: Unique username (3-100 characters)
    - **full_name**: User's full name
    - **password**: Password (minimum 8 characters)
    - **role**: User role (admin, manager, viewer)
    """
    return auth_service.register_user(db, user_data)
