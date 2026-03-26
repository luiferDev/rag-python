"""User database adapter for fastapi-users using SQLAlchemy."""

from typing import Generic, Optional, TypeVar

from fastapi_users.db import BaseUserDatabase
from fastapi_users import IntegerIDMixin
from sqlalchemy.orm import Session

from app.db.models import User
from app.db import SessionLocal


UP = TypeVar("UP")  # User protocol type


class SyncUserDatabase(BaseUserDatabase[User, int]):
    """
    Synchronous user database adapter using SQLAlchemy.
    
    Used for sync FastAPI dependency injection.
    """
    
    def __init__(self, session: Session):
        """
        Initialize with database session.
        
        Args:
            session: SQLAlchemy session
        """
        super().__init__(None)  # Pass None as async session for sync-only use
        self.session = session
    
    def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email address.
        
        Args:
            email: User email
            
        Returns:
            User if found, None otherwise
        """
        return self.session.query(User).filter(User.email == email).first()
    
    def get_by_id(self, id: int) -> Optional[User]:
        """
        Get user by ID.
        
        Args:
            id: User ID
            
        Returns:
            User if found, None otherwise
        """
        return self.session.get(User, id)
    
    def create(self, user: User) -> User:
        """
        Create a new user.
        
        Args:
            user: User instance to create
            
        Returns:
            Created user
        """
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user
    
    def update(self, user: User) -> User:
        """
        Update an existing user.
        
        Args:
            user: User instance to update
            
        Returns:
            Updated user
        """
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user
    
    def delete(self, user: User) -> None:
        """
        Delete a user.
        
        Args:
            user: User to delete
        """
        self.session.delete(user)
        self.session.commit()


# Sync dependency for FastAPI
def get_user_db() -> SyncUserDatabase:
    """
    Dependency to get user database.
    
    Yields:
        SyncUserDatabase instance
    """
    session = SessionLocal()
    try:
        yield SyncUserDatabase(session)
    finally:
        session.close()
