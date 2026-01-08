from fastapi import Depends, HTTPException, status
from app.core.security import verify_token
from app.core.security import oauth2_scheme
from app.services.email_service import email_service
from app.db.database import user_collection
from app.services.user_service import UserService
user_service = UserService(user_collection, email_service)

# Optional: provide as FastAPI dependency
def get_user_service():
    return user_service

async def get_current_user(token: str = Depends(oauth2_scheme)):
    user_id = verify_token(token)
    user = await user_service.get_user_by_id(user_id)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")

    return user
async def get_current_active_user(
    current_user = Depends(get_current_user)
):
    
    if not current_user.is_active:
        raise HTTPException(
            status_code=400,
            detail="Inactive user"
        )
    return current_user
