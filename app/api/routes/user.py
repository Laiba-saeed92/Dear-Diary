"""
User router: User profile and settings management.
All endpoints require authentication.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from app.models.user import User, UserUpdate, PasswordChange
from app.api.deps import get_current_active_user
from app.services.email_service import email_service
from typing import List
from app.api.deps import get_user_service
from app.services.user_service import UserService  # for typing only
#from app.core.security import verify_token
from app.api.deps import get_current_user, get_current_active_user


router = APIRouter()

# Get current user ("me")

@router.get("/me", response_model=User)
async def get_current_user_route(
    current_user: User = Depends(get_current_active_user)
):
    print("dd")
    return current_user



# Get all users (admin or general)

@router.get("/", response_model=List[User])
async def get_all_users(
    service: UserService = Depends(get_user_service),  current_user: User = Depends(get_current_user)
):
    """
    Get all users; requires active logged-in user
    """
    return service.get_all_users()


# Delete current user (soft delete)

@router.delete("/me")
async def delete_current_user(
    current_user: dict = Depends(get_current_active_user),  # safer as dict
    service: UserService = Depends(get_user_service)
):
    try:
        print("Current user:", current_user)
        deleted = service.soft_delete_user(current_user.get("id"))  # safe get
        print("Deleted result:", deleted)
        if not deleted:
            raise HTTPException(status_code=404, detail="User not found")
        return {"message": "User deleted successfully"}
    except Exception as e:
        print("DELETE /me error:", repr(e))
        raise HTTPException(status_code=500, detail=str(e))




# Update profile

@router.put("/profile", response_model=User)
async def update_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    service: UserService = Depends(get_user_service)
):
    update_data = user_update.dict(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields provided to update")

    updated_user = service.update_user(current_user, update_data)
    if not updated_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # If email is updated, send verification code
    if "email" in update_data:
        #code = UserService.generate_verification_code(updated_user.email)
        import secrets
        code = str(secrets.randbelow(9000) + 1000)
        await email_service.send_verification_code(updated_user["email"], code)
        return {
            **updated_user.dict(),
            "message": "Profile updated. Please verify your new email address.",
            "email_verified": False
        }

    return updated_user


# Change password

@router.put("/change-password")
async def change_password(
    password_change: PasswordChange,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service)
):
    print("Current user ID from token:", current_user["id"])

    if password_change.new_password != password_change.confirm_new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New passwords do not match")

    success = service.change_password(
        current_user["id"],
        password_change.current_password,
        password_change.new_password
    )
    if not success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")

    return {"message": "Password changed successfully"}



# Update notifications

@router.put("/notifications")
async def update_notifications(
    enabled: bool,
    current_user: User = Depends(get_current_active_user),
    service: UserService = Depends(get_user_service)
):
    updated_user = service.update_notification(current_user["id"], enabled)
    if not updated_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    return {"message": f"Notifications {'enabled' if enabled else 'disabled'} successfully"}


# Sign out (placeholder)

@router.post("/sign-out")
async def sign_out():
    return {"message": "Signed out successfully"}
