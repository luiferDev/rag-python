"""Authentication dependencies for FastAPI."""

from typing import Annotated, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt import DecodeError, ExpiredSignatureError, InvalidTokenError, decode
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal
from app.db.models import User, UserRole


# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db_session)]
) -> User:
    """
    Get current authenticated user from JWT token.
    
    Args:
        token: JWT access token
        db: Database session
        
    Returns:
        Current authenticated user
        
    Raises:
        HTTPException: If token is invalid, expired, or user not found
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm]
        )
        user_id: str = payload.get("sub")
        email: str = payload.get("email", "")
        
        if user_id is None:
            raise credentials_exception
        
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except (DecodeError, InvalidTokenError):
        raise credentials_exception
    
    user = db.get(User, int(user_id))
    if user is None:
        raise credentials_exception
    
    return user


async def get_current_user_optional(
    token: Annotated[Optional[str], Depends(oauth2_scheme)] = None,
    db: Annotated[Session, Depends(get_db_session)] = None
) -> Optional[User]:
    """
    Get current user if authenticated, None otherwise.
    
    This is useful for endpoints that support both authenticated
    and unauthenticated access.
    
    Args:
        token: JWT access token (optional)
        db: Database session
        
    Returns:
        Current user or None if not authenticated
    """
    if not token:
        return None
    
    try:
        return await get_current_user(token, db)
    except HTTPException:
        return None


def require_role(allowed_roles: list[UserRole]):
    """
    Create a dependency that requires specific roles.
    
    Args:
        allowed_roles: List of allowed user roles
        
    Returns:
        Dependency function
        
    Example:
        @router.get("/admin", dependencies=[Depends(require_role([UserRole.ADMIN]))])
        async def admin_only():
            ...
    """
    async def role_checker(
        current_user: Annotated[User, Depends(get_current_user)]
    ) -> User:
        """
        Check if current user has required role.
        
        Args:
            current_user: Current authenticated user
            
        Returns:
            Current user if authorized
            
        Raises:
            HTTPException: If user doesn't have required role
        """
        user_role = UserRole(current_user.role)
        
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {[r.value for r in allowed_roles]}"
            )
        
        return current_user
    
    return role_checker


# Pre-defined role dependencies
require_admin = require_role([UserRole.ADMIN])
require_user = require_role([UserRole.USER])


def get_db_session() -> Session:
    """
    Get database session for dependencies.
    
    Yields:
        SQLAlchemy session
    """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
