"""Authentication module for the SaaS application.

This module provides:
- JWT-based authentication using fastapi-users patterns
- User registration and login endpoints
- Password hashing utilities
- Role-based access control dependencies
"""

from app.auth.dependencies import (
    get_current_user,
    get_current_user_optional,
    require_admin,
    require_role,
    require_user,
)
from app.auth.router import router as auth_router

__all__ = [
    "auth_router",
    "get_current_user",
    "get_current_user_optional",
    "require_admin",
    "require_user",
    "require_role",
]
