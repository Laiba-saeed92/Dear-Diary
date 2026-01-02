"""User router... User profile and settings management All endpoints require authentication
"""
from fastapi import APIRouter, Depends, HTTPException, status
from app.models.user import User, UserUpdate, PasswordChange
from app.api.deps import get_current_active_user
from app.services.user_service import user_service
from app.services.email_service import email_service

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/me", response_model=User)
async def get_current_user_by_id(
    current_user: User = Depends(get_current_active_user)
):
    """Get current user information, Requires authentication
    """
    return current_user

@router.put("/profile", response_model=User) #we will do  updation of profile here
async def update_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_active_user)
):
    """
    Update user profile (username, email, full_name)
    Note: Changing email requires re-verification
    Requires authentication
    """
    try:
        updated_user = await user_service.update_user(
            current_user.id,
            user_update.dict(exclude_unset=True)
        )
        
        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # If email was changed, send verification code
        if "email" in user_update.dict(exclude_unset=True):
            code = await user_service.generate_verification_code(updated_user["email"])
            await email_service.send_verification_code(updated_user["email"], code)
            return {
                **updated_user,
                "message": "Profile updated. Please verify your new email address.",
                "email_verified": False
            }
        
        return updated_user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.put("/change-password")
async def change_password(
    password_change: PasswordChange,
    current_user: User = Depends(get_current_active_user)
):
    """
    Change password (requires current password)
    User must be logged in
    Requires authentication
    """
    # Validate password match
    if password_change.new_password != password_change.confirm_new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New passwords do not match"
        )
    
    try:
        success = await user_service.change_password(
            current_user.id,
            password_change.current_password,
            password_change.new_password
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to change password"
            )
        
        return {
            "message": "Password changed successfully"
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/settings")
async def get_settings(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get user settings
    Requires authentication
    """
    return {
        "user": current_user,
        "email_verified": current_user.email_verified,
        "notifications": True,
        "privacy": "public"
    }

