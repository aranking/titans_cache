"""
Custom exceptions for the application.
"""
from fastapi import HTTPException, status


class InventoryException(HTTPException):
    """Base exception for inventory operations."""
    pass


class NotFoundException(InventoryException):
    """Raised when a resource is not found."""
    
    def __init__(self, detail: str = "Resource not found"):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class ConflictException(InventoryException):
    """Raised when there's a conflict (e.g., duplicate entry)."""
    
    def __init__(self, detail: str = "Resource already exists"):
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=detail)


class InsufficientStockException(InventoryException):
    """Raised when there's not enough stock for an operation."""
    
    def __init__(self, detail: str = "Insufficient stock"):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class UnauthorizedException(InventoryException):
    """Raised when user is not authorized for an operation."""
    
    def __init__(self, detail: str = "Not authorized"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)
