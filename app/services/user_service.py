# app/services/user_service.py
import email
#from os import sync
import token
from typing import Optional, Dict
from datetime import datetime, timedelta
import secrets
from xml.parsers.expat import errors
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
from app.models.user import UserSignup
#from app.utils.email_utils import send_account_email


class UserService:
    #Initialize service
    def __init__(self, user_collection, email_service):
        self.user_collection = user_collection
        self.email_service = email_service
        # self.background_tasks = BackgroundTasks

    # USER FUNCTIONS
    def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        """Get user by ID, excluding password"""
        user = self.user_collection.find_one({"_id": ObjectId(user_id)})
        print("WHat is the user", user)
        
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
            {"$set": {"notification_enabled": enabled}}
        )

        return result.matched_count == 1
    
    
    
    
    
    def normalize_email(self, email: str) -> str:
        return email.strip().lower()
    
    

    # AUTH FUNCTIONS
    #signup
   
    async def signup(self, user_signup):
    
        user_data = user_signup.dict()
        email = self.normalize_email(user_data["email"])

        #Check if user exists (PyMongo in thread)
        existing = await asyncio.to_thread(
            self.user_collection.find_one,
            {"email": email, "is_deleted": False}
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
            "email": email,
            "password": hashed_password.decode("utf-8"),
            "first_name": user_data["first_name"],
            "last_name": user_data["last_name"],
            "email_verified": False,
            "signup_code": code,
            "otp_last_sent_at": datetime.utcnow(), 
            "is_deleted": False,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "reset_code_used": False,
            "deleted_at": None,
            "is_active": True,
            "notification_enabled": True,
            "fcmTokens": [],
            "provider": "email",          #ADD THIS
            "provider_id": None,
            
        }

        #Insert user (ONLY ONCE)
        await asyncio.to_thread(
            self.user_collection.insert_one,
            user
        )

        #Send email (async email service)
        await asyncio.to_thread(
            self.email_service.send_verification_code,
            email,
            code
        )

        print("verification code sent")

        return {
            "message": "User registered successfully. Verification code sent."
        }
        
        
        
        
    async def social_signup_or_login(
        self,
        email: str,
        first_name: str | None,
        last_name: str | None,
        provider: str,
        provider_id: str,
        fcmToken: str | None = None
    ):

        email = self.normalize_email(email)

        existing = await asyncio.to_thread(
        self.user_collection.find_one,
        {"email": email, "is_deleted": False}
    )

    # USER EXISTS
        if existing:

        # If account created with email/password
            
            existing_provider = existing.get("provider")

        # CASE 1: User created account using email/password
            if existing_provider == "email" or existing_provider is None:
            # Allow Google login
                await asyncio.to_thread(
                    self.user_collection.update_one,
                    {"_id": existing["_id"]},
                    {
                    "$set": {
                        "provider": provider,
                        "provider_id": provider_id,
                        "updated_at": datetime.utcnow()
                    }
                }
            )

                user = existing

        # CASE 2: Same provider (Google → Google login)
            elif existing_provider == provider:
                user = existing

        # CASE 3: Different provider (e.g. Facebook vs Google)
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"This account was created using {existing_provider}. Please login using that method."
                )


        else:
        #neww google user
            user = {
            "email": email,
            "password": None,
            "first_name": first_name or "",
            "last_name": last_name or "",
            "email_verified": True,
            "signup_code": None,
            "otp_last_sent_at": None,
            "is_deleted": False,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "reset_code_used": False,
            "deleted_at": None,
            "is_active": True,
            "notification_enabled": True,
            "fcmTokens": [],
            "provider": provider,
            "provider_id": provider_id,
        }

            result = await asyncio.to_thread(
                self.user_collection.insert_one,
                user
        )

            user["_id"] = result.inserted_id

    # Save FCM if provided
        if fcmToken:
            await asyncio.to_thread(
            self.user_collection.update_one,
            {"_id": user["_id"]},
            {"$addToSet": {"fcmTokens": fcmToken}}
        )

        token = create_access_token({"sub": str(user["_id"])})

        return {"access_token": token, "token_type": "bearer"}

        
        
        
        
    #verify signup
    def verify_signup_email(self, email: str, code: str):
        """Verify email endpoint logic (PyMongo safe)"""
        # Get the user
        user = self.user_collection.find_one({"email": email})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        OTP_VALIDITY_SECONDS = 5*60  # 5 min OTP validity

    # Check if OTP expired
        otp_sent_at = user.get("otp_last_sent_at")
        if not otp_sent_at or (datetime.utcnow() - otp_sent_at).total_seconds() > OTP_VALIDITY_SECONDS:
            raise HTTPException(status_code=400, detail="OTP expired. Please request a new one.")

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
    def login(self, email: str, password: str, fcmToken: str | None): 
        print("Received FCM token:", fcmToken)
        """Login endpoint logic"""
        email = self.normalize_email(email)
        user = self.user_collection.find_one({"email": email,"is_deleted": False})
        
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        if not bcrypt.checkpw(      #always use bcrypt.checkpw() in login.
            password.encode("utf-8"),
            user["password"].encode("utf-8") 
         ):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        
        # SOCIAL LOGIN PROTECTION
        if user.get("provider") != "email":
         raise HTTPException(
            status_code=400,
            detail=f"This account was created using {user.get('provider').capitalize()}. Please login using that method."
        )
        
        
        if not user.get("email_verified"):
            raise HTTPException(status_code=403, detail="Email not verified")
        if fcmToken:
            self.user_collection.update_one(
                {"_id": user["_id"]},
                {
                "$addToSet": {
                "fcmTokens": fcmToken
                }
            }
        )
    
        token = create_access_token({"sub": str(user["_id"])})
        return {"access_token": token, "token_type": "bearer"}
        
    


    #Forgot password -> send reset code
    async def send_reset_code(self, email: str):
        """Send password reset code"""
        user = self.user_collection.find_one({"email": email})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        code = str(secrets.randbelow(9000) + 1000)
        now = datetime.utcnow()
        self.user_collection.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                "reset_code": code,
                "reset_code_used": False,
                "otp_last_sent_at": now,
                "updated_at": now
            }
        }
        )
        # 3. Send email
        if not hasattr(self.email_service, "send_password_reset_code"):
          raise RuntimeError("EmailService.send_password_reset_code not implemented")

        self.email_service.send_password_reset_code(email, code)



    def verify_reset_code(self, email: str, code: str):
        user = self.user_collection.find_one({"email": email})
        if not user:
            raise HTTPException(404, "User not found")

        OTP_VALIDITY_SECONDS = 5*60

        otp_sent_at = user.get("otp_last_sent_at")
        if not otp_sent_at or (datetime.utcnow() - otp_sent_at).total_seconds() > OTP_VALIDITY_SECONDS:
            raise HTTPException(400, "OTP expired. Please request a new one.")

        if user.get("reset_code") != code:
            raise HTTPException(400, "Invalid OTP")

        if user.get("reset_code_used"):
            raise HTTPException(400, "OTP already used")

    # Mark OTP as used
        self.user_collection.update_one(
         {"_id": user["_id"]},
         {"$set": {"reset_code_used": True}}
    )

        return {"message": "OTP verified successfully"}

        



    #Reset password
    def reset_password(self, email: str, reset_code: str, new_password: str):
        user = self.user_collection.find_one({"email": email})

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        if user.get("reset_code") != reset_code:
            raise HTTPException(status_code=400, detail="Invalid reset code")


    # OPTIONAL: check expiration here if needed

        hashed = bcrypt.hashpw(
            new_password.encode("utf-8"),
            bcrypt.gensalt(10)
        ).decode("utf-8")

        self.user_collection.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                "password": hashed,
                "reset_code_used": False,
                "updated_at": datetime.utcnow()
                }
            }
        )

        return {"message": "Password reset successfully"}


#verify otp
    async def resend_otp(self, email: str, otp_type: str):
    
        OTP_VALIDITY_SECONDS = 5*60    # OTP expires after 60 seconds
        RESEND_COOLDOWN_SECONDS = 60  # Minimum time before resending OTP

        #Find user
        user = self.user_collection.find_one({"email": email})
        if not user:
            raise HTTPException(404, "User not found")

        now = datetime.utcnow()
        last_sent = user.get("otp_last_sent_at")

        # Check resend cooldown
        if last_sent:
            elapsed = (now - last_sent).total_seconds()
            if elapsed < RESEND_COOLDOWN_SECONDS:
                raise HTTPException(
                    status_code=429,
                    detail={
                        "message": "Please wait before resending",
                        "remaining_seconds": int(RESEND_COOLDOWN_SECONDS - elapsed)
                    }
                )

        # Generate new 4-digit OTP
        code = str(secrets.randbelow(9000) + 1000)

        # Prepare update data
        update_data = {
            "otp_last_sent_at": now,
            "updated_at": now
        }

        #  Update user document and send OTP email
        if otp_type == "verify_email":
            update_data["signup_code"] = code
            self.email_service.send_verification_code(
                email,
                code,
                
            )
        elif otp_type == "forgot_password":
            update_data["reset_code"] = code
            update_data["reset_code_used"] = False
            self.email_service.send_password_reset_code(
                email,
                code,
               
            )
        else:
            raise HTTPException(400, "Invalid OTP type")

        # Save new OTP and timestamp in DB
        self.user_collection.update_one(
            {"email": email},
            {"$set": update_data}
        )

        # Return cooldown info for frontend
        return {
            "message": "OTP resent successfully",
            "cooldown_seconds": RESEND_COOLDOWN_SECONDS,
            "otp_valid_seconds": OTP_VALIDITY_SECONDS
        }


    from bson import ObjectId

    async def remove_fcm_token(self, user_id: str, fcmToken: str):
        result = await self.user_collection.update_one(
            {"_id": ObjectId(user_id)},
            {
            "$pull": {
                "fcmTokens": fcmToken
            }
        }
    )
        return result.modified_count == 1
