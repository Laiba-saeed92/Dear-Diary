# app/services/user_service.py
from typing import Optional, Dict
from datetime import datetime, timedelta
import secrets
from passlib.context import CryptContext
from fastapi import HTTPException
from app.services.email_service import email_service
from app.db.database import user_collection
from app.core.security import create_access_token
from app.utils.serialize import serialize_doc

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto") #for password hashing

class UserService:
    # --- Initialize service ---
    def __init__(self, user_collection, email_service):
        self.user_collection = user_collection
        self.email_service = email_service

    # --- USER FUNCTIONS ---
    async def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        """Get user by ID, excluding password"""
        user = await self.user_collection.find_one({"_id": user_id})
        if user:
            user.pop("password", None)
        return serialize_doc(user) if user else None

    async def get_user_by_email(email: str, self) -> Optional[Dict]: 
        """Get user by email"""
        user = await self.user_collection.find_one({"email": email})
        if user:
            user.pop("password", None)
        return serialize_doc(user) if user else None

    async def get_all_users(self):  # admins only
        """Return all users excluding passwords"""
        users = []
        async for user in self.user_collection.find({}, {"password": 0}):
            users.append(serialize_doc(user))
        return users

    # --- AUTH FUNCTIONS ---
    #signup
    async def signup(self, user_signup):
        """User signup endpoint logic"""
        
        print("test", user_signup)
        existing = self.user_collection.find_one({"email": user_signup.email})
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")

        code = str(secrets.randbelow(9000) + 1000)  # 4-digit code

        user = {
            "email": user_signup.email,
            "password": user_signup.password,
            "first_name": user_signup.first_name,
            "last_name": user_signup.last_name,
            "email_verified": False,
            "signup_code": code,
            "created_at": datetime.utcnow()
        }

        self.user_collection.insert_one(user)
        self.email_service.send_verification_code(user_signup.email, code)

    #verify signup
    async def verify_signup_email(self, email: str, code: str):
        """Verify email endpoint logic"""
        user = await self.user_collection.find_one({"email": email})
        if not user or user.get("signup_code") != code:
            raise HTTPException(status_code=400, detail="Invalid verification code")

        await self.user_collection.update_one(
            {"_id": user["_id"]},
            {
                "$set": {"email_verified": True},
                "$unset": {"signup_code": ""} # remove code after verification
            }
        )

    #Login
    async def login(self, email: str, password: str):
        """Login endpoint logic"""
        user = await self.user_collection.find_one({"email": email})
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if not pwd_context.verify(password, user["password"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if not user.get("email_verified"):
            raise HTTPException(status_code=403, detail="Email not verified")

        token = create_access_token({"sub": str(user["_id"])})
        return {"access_token": token, "token_type": "bearer"}

    #Forgot password -> send reset code
    async def send_reset_code(self, email: str):
        """Send password reset code"""
        user = await self.user_collection.find_one({"email": email})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        code = str(secrets.randbelow(9000) + 1000)
        await self.user_collection.update_one(
            {"_id": user["_id"]},
            {"$set": {"reset_code": code, "reset_code_used": False}}
        )
        await self.email_service.send_password_reset_code(email, code)

    #Verify reset code
    async def verify_reset_code(self, email: str, code: str):
        """Verify reset code endpoint"""
        user = await self.user_collection.find_one({
            "email": email,
            "reset_code": code,
            "reset_code_used": False
        })
        if not user:
            raise HTTPException(status_code=400, detail="Invalid verification code")
        await self.user_collection.update_one(
            {"_id": user["_id"]},
            {"$set": {"reset_code_used": True}}
        )

    #Reset password
    async def reset_password(self, email: str, new_password: str):
        """Reset password endpoint logic"""
        user = await self.user_collection.find_one({"email": email})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        await self.user_collection.update_one(
            {"_id": user["_id"]},
            {"$set": {"password": pwd_context.hash(new_password)}, "$unset": {"reset_code": ""}}
        )
