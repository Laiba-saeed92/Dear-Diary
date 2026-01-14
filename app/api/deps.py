from fastapi import Depends, HTTPException, status
from app.core.security import verify_token
#from app.core.security import oauth2_scheme
from app.services.email_service import email_service
from app.db.database import user_collection
from app.services.user_service import UserService
user_service = UserService(user_collection, email_service)
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.security import verify_token  # function to decode/verify JWT
from app.services.user_service import UserService  # your user service

# Create an HTTPBearer instance
bearer_scheme = HTTPBearer()
#Optional: provide as FastAPI dependency
def get_user_service() -> UserService:
    """
    Factory function to get a new UserService instance.
    """
    return UserService(user_collection, email_service)

# Dependency to get current user from token
def get_current_user(
    user_id: str = Depends(verify_token),
    service: UserService = Depends(get_user_service)
):
    """
    Fetch the current user from DB using the token's user_id.
    """
    print("jhk", user_id)
    user = service.get_user_by_id(user_id)
    
    
    
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return user

# Dependency: get current active user

async def get_current_active_user(
    current_user=Depends(get_current_user)
):
    """
    Ensure current user is active.
    """
    
    print("ssd", current_user)
    
    # if not current_user.is_active:
    #     raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")
    
    return current_user