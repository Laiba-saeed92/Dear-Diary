# app/api/routes/auth.py
from fastapi import APIRouter, Depends, HTTPException, status
from app.models.user import (
    UserSignup, UserLogin, VerifyEmailRequest, ForgotPasswordRequest,
    VerifyResetCodeRequest, ResetPasswordRequest
)
from app.api.deps import get_user_service
from app.services.user_service import UserService, send_account_email
from fastapi import BackgroundTasks
#Auth router often skips response models bcz auth responses are usually Just messages, tokens, documents api outputs
#Request models are REQUIRED tells What data the user sends and Response models are OPTIONAL tellsWhat data the API returns,Shapes the response and Hides extra fields
router = APIRouter()

#First we will make signup api endpoint
#Routes call service CLASSES, not service instances
@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(user_signup: UserSignup, service: UserService = Depends(get_user_service)):
    """ user signup endpoint"""
    await service.signup(user_signup, BackgroundTasks)
    return {
        "message": "User signed up successfully. we've sent a 4-digit verification code to your provided email. Enter the code below to verify your email address."
    }

#Email verification endpoint
@router.post("/verify-email")
async def verify_email(verify_request: VerifyEmailRequest, service: UserService = Depends(get_user_service)):
    await service.verify_signup_email(verify_request.email, verify_request.code)
    return {"message": "Email verified successfully"}

#Login endpoint
@router.post("/login")
async def login(user_login: UserLogin, service: UserService = Depends(get_user_service)):
    return await service.login(user_login.email, user_login.password)

#Forgot password endpoint
@router.post("/forgot-password")
async def forgot_password(forgot_password: ForgotPasswordRequest, service: UserService = Depends(get_user_service)):
    await service.send_reset_code(forgot_password.email)
    return {"message": "Enter below the code sent to your provided email."}

#verify reset code endpoint
@router.post("/verify-reset-code")
async def verify_reset_code(verify_reset_code: VerifyResetCodeRequest, service: UserService = Depends(get_user_service)):
    await service.verify_reset_code(verify_reset_code.email, verify_reset_code.code)
    return {"message": "Your email has been verified, you can now reset your password"}

#Reset password endpoint
@router.post("/reset-password")
async def reset_password(reset_password: ResetPasswordRequest, service: UserService = Depends(get_user_service)):
    if reset_password.new_password != reset_password.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    await service.reset_password(reset_password.email, reset_password.new_password)
    return {"message": "Password reset successfully"}


@router.get("/test-email")
async def test_email(background_tasks: BackgroundTasks):
    await send_account_email(
        background_tasks,
        "shayanumar5555@gmail.com",
        "Test Email",
        "SMTP is working!"
    )
    return {"message": "Test email sent"}
