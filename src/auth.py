"""Authentication utilities for password hashing and verification."""

from passlib.context import CryptContext
from fastapi import Request, HTTPException, status, Depends
from typing import Optional

# Create password context for hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against a hashed password.
    
    Args:
        plain_password: The plain text password to verify
        hashed_password: The hashed password to compare against
        
    Returns:
        bool: True if passwords match, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    Hash a plain text password.
    
    Args:
        password: The plain text password to hash
        
    Returns:
        str: The hashed password
    """
    return pwd_context.hash(password)


def get_current_user(request: Request) -> Optional[bool]:
    """
    Check if user is authenticated based on cookie.
    
    Args:
        request: The incoming request
        
    Returns:
        bool: True if authenticated, None otherwise
    """
    user_authenticated = request.cookies.get("user_authenticated")
    if user_authenticated != "true":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    return True


# Dependency for protected routes
get_current_user_dependency = Depends(get_current_user)