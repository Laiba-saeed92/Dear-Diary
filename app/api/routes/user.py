"""User router... User profile and settings management All endpoints require authentication
"""
from fastapi import APIRouter, Depends, HTTPException, status
from app.models.user import User, UserUpdate, PasswordChange
from app.api.deps import get_current_active_user
from app.services.user_service import user_service
from app.services.email_service import email_service
from typing import List,  Dict, Optional 

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=User)
async def get_current_user_by_id(
    current_user: User = Depends(get_current_active_user)
):
    """Get current user information, Requires authentication
    """
    return current_user

@router.get("/", response_model=List[User])
async def get_all_users():
    """
    Get all users and this endpoint is mainly for admin purposes
    """
    return await user_service.get_all_users()

@router.delete("/me")
async def delete_current_user(
    current_user=Depends(get_current_active_user),
):
    """ Delete logged in user and will requires auth
    """
    deleted= await user_service.soft_delete_user(current_user["id"]) #Soft delete solves all of this,Soft delete solves all of this,User is blocked from login,Admin can restore account
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted successfully"}
    

@router.put("/profile", response_model=User) #we will do  updation of profile here
async def update_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_active_user)
):
    """
    Update user profile (first_name, last_name)
    """
    update_data = user_update.dict(exclude_unset=True) # #Only include fields that the client actually sent.


    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided to update"
        )

    updated_user = await user_service.update_profile(
        user_id=current_user.id,
        update_data=update_data
    )

    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    
    
    if "email" in update_data:
            code = await user_service.generate_verification_code(updated_user["email"])
            await email_service.send_verification_code(updated_user["email"], code)

            return {
                **updated_user,
                "message": "Profile updated. Please verify your new email address.",
                "email_verified": False
            }

    return updated_user
  
    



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

@router.put("/notifications", response_model=User)
async def update_notifications(
    enabled: bool,
    current_user=Depends(get_current_active_user) #only logged-in users can access the endpoint
):
    return await user_service.update_notifications(current_user["id"], enabled)



@router.post("/Sign Out")
async def Sign_Out():
    return{"message":"Signed Out successfully"}
           