from pydantic import BaseModel, EmailStr, validator
from typing import Optional

class User(BaseModel): #for user router responses
    id: str
    username: str
    email: str
    full_name: Optional[str] = None
    created_at: str
    is_active: bool = True
    email_verified: bool = False

class UserCreate(BaseModel): #for auth router and service
    username: str
    email: EmailStr
    password: str
    full_name: Optional[str] = None

class UserSignup(BaseModel): #for auth  router n service
    username: str
    email: EmailStr
    password: str
    full_name: Optional[str] = None

class UserLogin(BaseModel): #also for auth router n service
    username: str
    password: str

class UserUpdate(BaseModel):    #for user profile updation
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None

class PasswordChange(BaseModel):
    current_password: str
    new_password: str
    confirm_new_password: str
    
    @validator('confirm_new_password')
    def passwords_match(cls, v, values):
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v

class PasswordResetRequest(BaseModel):
    email: EmailStr

class PasswordResetCode(BaseModel):
    email: EmailStr
    code: str

class PasswordReset(BaseModel):
    email: EmailStr
    code: str
    new_password: str
    confirm_new_password: str
    
    @validator('confirm_new_password')
    def passwords_match(cls, v, values):
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v

class EmailVerificationRequest(BaseModel):
    email: EmailStr

class EmailVerificationCode(BaseModel):
    email: EmailStr
    code: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Optional[User] = None
    message: Optional[str] = None