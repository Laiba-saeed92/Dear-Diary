from pydantic import BaseModel, EmailStr, field_validator, Field, model_validator
from typing import Optional
from datetime import datetime

class User(BaseModel): #for user router responses
    id: str
    first_name: str
    last_name: str
    email: str
    password: str
    created_at: datetime
    is_active: bool = True
    is_deleted: bool = False
    email_verified: bool = False
    deleted_at: Optional[datetime] = None
    notification_enabled: bool= True
    
class UserUpdate(BaseModel):    #for user profile updation
    first_name: Optional[str]= None
    last_name: Optional[str]= None
    email: Optional[str]= None
    
class PasswordChange(BaseModel): #for user change password
    current_password: str
    new_password: str
    confirm_new_password: str
    
    '''@field_validator('confirm_new_password')
    def passwords_match(cls, v, values):
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v'''

class UserCreate(BaseModel): #for auth router and service
    first_name: str
    last_name: str
    email: EmailStr
    password: str= Field( min_length=6)
    
#For signup
class UserSignup(BaseModel): #for auth  router n service
    first_name: str
    last_name: str
    email: EmailStr
    password: str= Field(min_length=6)
 
#Verifying email after signing up
class VerifyEmailRequest(BaseModel):
    email: EmailStr
    code: str
    
#For login
class UserLogin(BaseModel): #also for auth router n service
    email: str
    password: str

#For forgot password

class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class VerifyResetCodeRequest(BaseModel): #code sent to the provided email for resetting password
    email: EmailStr
    code: str


class ResetPasswordRequest(BaseModel): #after verifying code user can reset password
    email: EmailStr
    reset_code: str
    new_password: str = Field(min_length=6)
    confirm_password: str = Field(min_length=6)

    
    @model_validator(mode="after")
    def passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


#class EmailVerificationCode(BaseModel):
    #email: EmailStr
    #code: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Optional[User] = None
    message: Optional[str] = None


class ResendOTPRequest(BaseModel):
    email: EmailStr
    type: str       # "verify_email" | "forgot_password"
    