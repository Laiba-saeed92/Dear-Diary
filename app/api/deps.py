from fastapi import Depends, HTTPException, status
from app.core.security import verify_token
from app.services.user_service import user_service
from app.core.security import oauth2_scheme
#from app.services.email_service import email_service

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
