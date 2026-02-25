# app/api/routes/auth.py
from fastapi import APIRouter, Depends, HTTPException, status
from app.models.user import (
    UserSignup, UserLogin, VerifyEmailRequest, ForgotPasswordRequest,
    VerifyResetCodeRequest, ResetPasswordRequest ,ResendOTPRequest,LogoutRequest
)
from app.api.deps import get_user_service
from app.services.user_service import UserService #,send_account_email
from app.api.deps import get_current_active_user

#from fastapi import BackgroundTasks

#Auth router often skips response models bcz auth responses are usually Just messages, tokens, documents api outputs
#Request models are REQUIRED tells What data the user sends and Response models are OPTIONAL tellsWhat data the API returns,Shapes the response and Hides extra fields
router = APIRouter()

#First we will make signup api endpoint
#Routes call service CLASSES, not service instances
@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(user_signup: UserSignup, service: UserService = Depends(get_user_service)):
    """ user signup endpoint"""
    await service.signup(user_signup)
    return {
        "message": "User signed up successfully. we've sent a 4-digit verification code to your provided email. Enter the code below to verify your email address."
    }

#Email verification endpoint
@router.post("/verify-email")
def verify_email(
    verify_request: VerifyEmailRequest,
    service: UserService = Depends(get_user_service)
):
    return service.verify_signup_email(
        verify_request.email,
        verify_request.code
    )


#Login endpoint
@router.post("/login")
def login(user_login: UserLogin, service: UserService = Depends(get_user_service)):
    return service.login(user_login.email, user_login.password, fcmToken=user_login.fcmToken)

#Forgot password endpoint
@router.post("/forgot-password")
async def forgot_password(forgot_password: ForgotPasswordRequest, service: UserService = Depends(get_user_service)): #Route: can stay async (for FastAPI), but do not await a sync function
    await service.send_reset_code(forgot_password.email)
    return {"message": "Enter below the code sent to your provided email."}

#verify reset code endpoint
@router.post("/verify-reset-code")
async def verify_reset_code(verify_reset_code: VerifyResetCodeRequest, service: UserService = Depends(get_user_service)):
    service.verify_reset_code(verify_reset_code.email, verify_reset_code.code)
    return {"message": "Your email has been verified, you can now reset your password"}

#Reset password endpoint
@router.post("/reset-password")
async def reset_password(reset_password: ResetPasswordRequest, service: UserService = Depends(get_user_service)):
  
    return service.reset_password(email=reset_password.email,
        reset_code=reset_password.reset_code,
        new_password=reset_password.new_password,
    )
    

# app/api/routes/auth.py

@router.post("/resend-otp")
async def resend_otp(
    data: ResendOTPRequest,
    service: UserService = Depends(get_user_service)
):
    await service.resend_otp(data.email, data.type)
    return {"message": "Verification code resent"}


@router.post("/logout")
async def logout(
    data: LogoutRequest,
    service: UserService = Depends(get_user_service),
    current_user: dict = Depends(get_current_active_user)
    ):
    await service.remove_fcm_token(
        user_id=current_user["id"],
        fcmToken=data.fcmToken
    )
    return {"message": "Logged out successfully"}


from fastapi import APIRouter, HTTPException
from datetime import datetime
from bson import ObjectId
from app.services import oauth_service, user_service

from app.schemas.auth_schema import (
    GoogleAuthRequest,
    TokenResponse
)
from app.services.oauth_service import (
    verify_google_token
)
from app.utils.jwt_handler import create_access_token
from app.db.database import user_collection


@router.post("/google", response_model=TokenResponse)
async def google_auth(payload: GoogleAuthRequest,service: UserService = Depends(get_user_service)):

    idinfo = verify_google_token(payload.id_token)

    if not idinfo:
        raise HTTPException(status_code=400, detail="Invalid Google token")

    user = await service.social_signup_or_login(
        email=idinfo["email"],
        first_name=idinfo.get("first_name"),
        last_name=idinfo.get("last_name"),
        provider="google",
        provider_id=idinfo["provider_id"],
        fcmToken=payload.fcmToken,
    )

    return user


    