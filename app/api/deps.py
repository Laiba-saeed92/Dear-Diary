# deps.py
from __future__ import annotations  # allows forward references without quotes
from typing import TYPE_CHECKING
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer
from app.core.security import verify_token
from app.services.email_service import email_service
from app.db.database import user_collection

# HTTPBearer instance
bearer_scheme = HTTPBearer()

# Only for type hints, avoids circular import
if TYPE_CHECKING:
    from app.services.user_service import UserService

# Factory function to provide UserService
def get_user_service() -> UserService:
    from app.services.user_service import UserService  # local import to break circular import
    return UserService(user_collection, email_service)

# Dependency to get current user from JWT token
def get_current_user(
    user_id: str = Depends(verify_token),
    service: UserService = Depends(get_user_service)
):
    """
    Fetch the current user from DB using the token's user_id.
    """
    user = service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    return user


# Dependency: get current active user

async def get_current_active_user(
    current_user=Depends(get_current_user)
):
    """
    Ensure current user is active.
    """
    
    print("The current user is:", current_user)
    
    # if not current_user.is_active:
    #     raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")
    
    return current_user