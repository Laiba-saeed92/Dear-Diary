# app/services/user_service.py
from typing import Optional, Dict
from datetime import datetime, timedelta
import secrets
from fastapi import HTTPException, status
from app.services.email_service import email_service
from app.db.database import user_collection
from app.core.security import create_access_token
from app.utils.serialize import serialize_doc
import bcrypt
import asyncio
from bson import ObjectId
from app.utils.serialize import serialize_doc
from bson.errors import InvalidId
#from app.utils.email_utils import send_account_email


class UserService:
    # --- Initialize service ---
    def __init__(self, user_collection, email_service):
        self.user_collection = user_collection
        self.email_service = email_service
        # self.background_tasks = BackgroundTasks

    # --- USER FUNCTIONS ---
    def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        """Get user by ID, excluding password"""
        user = self.user_collection.find_one({"_id": ObjectId(user_id)})
        print("WHat is teh user", user)
        
        # if user:
        #     user.pop("password", None)
            
        return serialize_doc(user) if user else None

    def get_user_by_email(self ,email: str) -> Optional[Dict]: 
        """Get user by email"""
        user = self.user_collection.find_one({"email": email})
        if user:
            user.pop("password", None)
        return serialize_doc(user) if user else None

    def get_all_users(self):  # admins only
        """Return all users excluding passwords"""
        users = []
        for user in self.user_collection.find({}, {"password": 0}):
            users.append(serialize_doc(user))
        return users
    
    
    
    def soft_delete_user(self, user_id: str) -> bool:
       if not user_id:
        print("No user_id provided")
        return False
       try:
        obj_id = ObjectId(user_id)
       except InvalidId:
        print("Invalid user_id:", user_id)
        return False  # prevent 500

       result = self.user_collection.update_one(
        {"_id": obj_id, "is_deleted": {"$ne": True}},
        {"$set": {
            "is_deleted": True,
            "is_active": False,
            "deleted_at": datetime.utcnow()
        }}
        )
       return result.modified_count == 1

    
    
    
                                                      
    def update_user(self, current_user:dict, update_data):
        
        user= self.user_collection.find_one_and_update({
            "_id": ObjectId(current_user["id"])},
            {"$set": update_data},
            return_document= True
        )
        if not user:
            return None
        return serialize_doc(user)
    
    
    
    
    def change_password(
        self,
        user_id: str,
        current_password: str,
        new_password: str
    ) -> dict:
        """
        Change user's password securely.
        Raises HTTPException if user not found or current password is wrong.
        Returns success message dict.
        """

        #  Fetch user
        user = self.user_collection.find_one({
            "_id": ObjectId(user_id),
            "is_active": True,
            "is_deleted": {"$ne": True}
        })
        

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        #Verify current password
        if not bcrypt.checkpw(
            current_password.encode("utf-8"),
            user["password"].encode("utf-8")
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )

        #Hash new password
        salt = bcrypt.gensalt(10)
        hashed_password = bcrypt.hashpw(
            new_password.encode("utf-8"),
            salt
        ).decode("utf-8")

        # Update password and clear reset_code
        result = self.user_collection.update_one(
            {"_id": user["_id"]},
            {
                "$set": {"password": hashed_password},
                "$unset": {"reset_code": 1}
            }
        )

        if result.modified_count != 1:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update password"
            )

        # 5Return success
        return {"message": "Password changed successfully"}
    
    
       
    def update_notification(self, user_id: str, enabled: bool) -> bool:
        """
        Update the user's notification preference.
        Returns True if update succeeded, False if user not found.
        """

        result =  self.user_collection.update_one(
            {"_id": ObjectId(user_id), "is_deleted": {"$ne": True}},
            {"$set": {"notifications_enabled": enabled}}
        )

        return result.matched_count == 1
    
    
    
    

    # AUTH FUNCTIONS
    #signup
   
    async def signup(self, user_signup):
        user_data = user_signup.dict()

        #Check if user exists (PyMongo in thread)
        existing = await asyncio.to_thread(
            self.user_collection.find_one,
            {"email": user_data["email"]}
        )

        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")

        #Hash password
        salt = bcrypt.gensalt(10)
        hashed_password = bcrypt.hashpw(
            user_data["password"].encode("utf-8"),
            salt
        )

        #Generate verification code
        code = str(secrets.randbelow(9000) + 1000)

        user = {
            "email": user_data["email"],
            "password": hashed_password.decode("utf-8"),
            "first_name": user_data["first_name"],
            "last_name": user_data["last_name"],
            "email_verified": False,
            "signup_code": code,
            "is_deleted": False,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }

        #Insert user (ONLY ONCE)
        await asyncio.to_thread(
            self.user_collection.insert_one,
            user
        )

        #Send email (async email service)
        await self.email_service.send_verification_code(
            user_data["email"],
            code
        )

        print("verification code sent")

        return {
            "message": "User registered successfully. Verification code sent."
        }

        
        
    #verify signup
    def verify_signup_email(self, email: str, code: str):
        """Verify email endpoint logic (PyMongo safe)"""
        # Get the user
        user = self.user_collection.find_one({"email": email})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Check OTP code
        if user.get("signup_code") != code:
            raise HTTPException(status_code=400, detail="Invalid verification code")

        # Mark email verified
        self.user_collection.update_one(
            {"_id": user["_id"]},
            {
                "$set": {"email_verified": True},
                "$unset": {"signup_code": ""}
            }
        )

        return {"message": "Email verified successfully"}
    

        

    #Login
    def login(self, email: str, password: str): 
        """Login endpoint logic"""
        user = self.user_collection.find_one({"email": email})
        
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        if not bcrypt.checkpw(      #always use bcrypt.checkpw() in login.
            password.encode("utf-8"),
            user["password"].encode("utf-8")
         ):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        if not user.get("email_verified"):
            raise HTTPException(status_code=403, detail="Email not verified")

        token = create_access_token({"sub": str(user["_id"])})
        return {"access_token": token, "token_type": "bearer"}



    #Forgot password -> send reset code
    async def send_reset_code(self, email: str):
        """Send password reset code"""
        user = self.user_collection.find_one({"email": email})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        code = str(secrets.randbelow(9000) + 1000)
        self.user_collection.update_one(
            {"_id": user["_id"]},
            {"$set": {"reset_code": code, "reset_code_used": False}}
        )
        # 3. Send email
        if not hasattr(self.email_service, "send_password_reset_code"):
          raise RuntimeError("EmailService.send_password_reset_code not implemented")

        await self.email_service.send_password_reset_code(email, code)



    #Verify reset code
    def verify_reset_code(self, email: str, code: str):
        """Verify reset code endpoint"""
        user = self.user_collection.find_one({
            "email": email,
            "reset_code": code,
            "reset_code_used": False
        })
        if not user:
            raise HTTPException(status_code=400, detail="Invalid verification code")
        self.user_collection.update_one(
            {"_id": user["_id"]},
            {"$set": {"reset_code_used": True}}
        )

    #Reset password
    def reset_password(self, email: str,reset_code: str, new_password: str):
        """Reset password endpoint logic"""
        user = self.user_collection.find_one({
        "email": email,
        "reset_code": reset_code})
        if not user:
            raise HTTPException(status_code=400, detail="Invalid email or reset code")
        #hash new password using bcrypt (same as signup)
        salt = bcrypt.gensalt(10)
        hashed_password = bcrypt.hashpw(
        new_password.encode("utf-8"),
        salt
        ).decode("utf-8")
        self.user_collection.update_one(
            {"_id": user["_id"]},
            {"$set": {"password": hashed_password}, "$unset": {"reset_code": ""}}
        )

 
            
                                                    
                                        

                                        
                                        
                                        