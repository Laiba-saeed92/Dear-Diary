from fastapi import APIRouter, Depends, HTTPException, status
from app.models.user import (
    UserSignUp, UserLogin, VerifyEmailRequest, ForgotPasswordRequest
)
from app.models.user import  VerifyRestCodeRequest, ResetPassordRequest
#Auth router often skips response models bcz auth responses are usually Just messages, tokens, documents api outputs
#Request models are REQUIRED tells What data the user sends and Response models are OPTIONAL tellsWhat data the API returns,Shapes the response and Hides extra fields
from app.services import user_service
router = APIRouter(prefix="/auth", tags=["auth"])
#First we will make signup api endpoint
@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup( user_signup:UserSignUp):
    """ user signup endpoint"""
    await user_service.signup(user_signup)
    return {
        "message": "User signed up successfully. we've sent a 4-digit verification code to your provided email. Enter the code below to verify your emqail address."
        
    }
#Email verification endpoint
@router.post("/verify-email")
async def verify_email(verify_request: VerifyEmailRequest):
    await user_service.verify_signup_email(verify_request.email, verify_request.code)
    return {"message": "Email verified successfully"}

#Login endpoint
@router.post("/login")
async def login(user_login: UserLogin):
    return await user_service.login(user_login.email, user_login.password)

#Forgot password endpoint
@router.post("/forgot-password")
async def forgot_password(forgot_password: ForgotPasswordRequest):
    await user_service.send_reset_code(forgot_password.email)
    return{
        "message": "Enter below the code sent to your provided email."
    }

#verify reset code endpoint
@router.post("/verify-reset-code")
async def verify_reset_code(verify_reset_code: VerifyResetCodeRequest):
    await user_service.verify_reset_code(verify_reset_code.email, verify_reset_code.code)
    return {
        "message": "Your email has been verified, you can now reset your password"
    }

#Reset password endpoint
@router.post("/reset-password")
async def reset_password(reset_password: ResetPasswordRequest):
    if reset_password.new_password != reset_password.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    await user_service.reset_password(reset_password.email, reset_password.new_password)
    return {
        "message": "Password reset successfully"
    }