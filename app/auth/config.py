"""Authentication configuration for fastapi-users."""

from typing import Any, Union

from fastapi import FastAPI
from fastapi_users import FastAPIUsers
from fastapi_users.authentication import AuthenticationBackend, JWTStrategy
from fastapi_users.password import PasswordHelperProtocol

from app.config import settings
from app.db.models import User


# Password helper - uses bcrypt by default
password_helper: PasswordHelperProtocol[User] = PasswordHelperProtocol()


def get_jwt_strategy() -> JWTStrategy:
    """Create JWT strategy for access token generation."""
    return JWTStrategy(
        secret=settings.secret_key,
        algorithm=settings.jwt_algorithm,
        lifetime_seconds=settings.access_token_expire_minutes * 60,
    )


# Create authentication backend
auth_backend = AuthenticationBackend(
    name="jwt",
    transport_cookieTransport_cookie_name="access_token",
    get_strategy=get_jwt_strategy,
)


def create_fastapi_users(app: FastAPI) -> FastAPIUsers[User]:
    """
    Create and configure FastAPIUsers instance.
    
    Args:
        app: FastAPI application instance
        
    Returns:
        Configured FastAPIUsers instance
    """
    fastapi_users = FastAPIUsers[User, int](
        get_user_database=get_user_db,
        user_model=User,
        password_helper=password_helper,
        auth_backend=auth_backend,
    )
    
    return fastapi_users


# Import this at the end to avoid circular imports
from app.auth.database import get_user_db
