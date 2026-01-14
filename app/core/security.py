from jose import JWTError, jwt
import os 
from datetime import datetime, timedelta
from typing import Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from app.core.config import settings
from fastapi import HTTPException, Depends
from fastapi import status
#from fastapi.security import OAuth2PasswordBearer

# Security is a toolbox (hash password, verify password, create token, verify token)
#oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login") #oken extraction method
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

bearer_scheme = HTTPBearer()

''' 1. Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)'''

# 2. JWT settings
SECRET_KEY = settings.SECRET_KEY
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 #You could set access token to last days/weeks but this is less secure. If someone steals your token, they can access your account for a long time later we will add refresh tokens along with access tokens.

# 3. Create JWT token
'''What login does .User enters email + password.Backend (auth_service.login) checks:email exists,password correct.
If everything is correct → backend creates a new token using create_access_token.Backend returns the token to the user.: at this point, theres nothing to verify yet. The user hasn’t sent a token before — they are just requesting it.
'''

# Create JWT token

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta if expires_delta else timedelta(days=7))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


# Verify token and get user_id

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> str:
    """
    Decode JWT token and return user_id ('sub').
    Used for all protected routes.
    """
    
    print("uik")
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
        return user_id
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
