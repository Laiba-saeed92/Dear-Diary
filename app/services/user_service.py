# app/services/user_service.py
from typing import Optional, Dict
from datetime import datetime, timedelta
import secrets
from fastapi import HTTPException, BackgroundTasks
from app.services.email_service import email_service
from app.db.database import user_collection
from app.core.security import create_access_token
from app.utils.serialize import serialize_doc
import bcrypt
#from app.utils.email_utils import send_account_email


'''try:
    from fastapi_mail import FastMail, MessageSchema
    from app.core.config import conf
except Exception as e:
    print("Unable to import fastapi mail")


fm = FastMail(conf)

async def send_account_email(background_tasks, to_email: str, subject: str, body: str):
    """
    Sends an email asynchronously using FastMail + BackgroundTasks.
    """
    message = MessageSchema(
        subject=subject,
        recipients=[to_email],
        body=body,
        subtype="plain"
    )
    background_tasks.add_task(fm.send_message, message)
'''



class UserService:
    # --- Initialize service ---
    def __init__(self, user_collection, email_service):
        self.user_collection = user_collection
        self.email_service = email_service
        # self.background_tasks = BackgroundTasks

    # --- USER FUNCTIONS ---
    async def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        """Get user by ID, excluding password"""
        user = await self.user_collection.find_one({"_id": user_id})
        if user:
            user.pop("password", None)
        return serialize_doc(user) if user else None

    async def get_user_by_email(self ,email: str) -> Optional[Dict]: 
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

    # AUTH FUNCTIONS
    #signup
    async def signup(self, user_signup):
        """User signup endpoint logic 
        
        """
        user_data = user_signup.dict()
        existing = self.user_collection.find_one({"email": user_data["email"]})
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")

        salt = bcrypt.gensalt(10)
        hashed_password = bcrypt.hashpw(user_data["password"].encode('utf-8'), salt)
        code = str(secrets.randbelow(9000) + 1000)  # 4-digit code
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

        '''try:
            await send_account_email(background_task, user_data["email"],"User Account Created", f"Hello {user_data['first_name']} your OTP is: {code}")
        except Exception as e:
            raise HTTPException(400, detail="unable to send otp to user")'''
        
        self.user_collection.insert_one(user)
        await self.email_service.send_verification_code(user_data["email"], code)
        print("verification code sent")
        
        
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
