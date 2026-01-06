from jose import JWTError, jwt
import os 
from datetime import datetime, timedelta
from typing import Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from app.core.config import settings
from fastapi.security import OAuth2PasswordBearer

# Security is a toolbox (hash password, verify password, create token, verify token)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login") #oken extraction method


# 1. Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

# 2. JWT settings
SECRET_KEY = settings.SECRET_KEY
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 #You could set access token to last days/weeks but this is less secure. If someone steals your token, they can access your account for a long time later we will add refresh tokens along with access tokens.

# 3. Create JWT token
'''What login does .User enters email + password.Backend (auth_service.login) checks:email exists,password correct.
If everything is correct → backend creates a new token using create_access_token.Backend returns the token to the user.: at this point, theres nothing to verify yet. The user hasn’t sent a token before — they are just requesting it.
'''

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None): #data → payload, e.g., {"sub": user_id}
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=7)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str): #verify_token is used after login, for protected routes when Writing a diary entry, Updating profile settings when req goes
    """
    Frontend sends request:
    POST /entries (request)
    Authorization: Bearer <access_token>
    Backend uses verify_token to check Is the token valid?Is it signed by our backend?Has it expired?
    If valid → backend extracts user ID from token (payload["sub"]) and allows the request,If invalid -> backend rejects request
    Verify JWT access token and return payload
    """
    try:
        payload = jwt.decode( #json web token is a small secure pass that proves who you are after you log in.
            token,
            SECRET_KEY, #secret key only backend knows
            algorithms=[ALGORITHM] #Header says how the token was created
        )
        return payload #Payload contains data about the user:sub → who the user is user_id and exp → when token expires
    except JWTError:
        return None
'''At login: the user doesnt have a token yet → nothing to verify
 After login: every request will carry the token, which must be verified
 So verify_token is not for login, it’s for all requests after login.'''