from typing import Optional, Dict
from datetime import datetime, timedelta
import uuid
import secrets
from app.core.config import settings
from app.core.security import verify_password, get_password_hash, create_access_token
from app.utils.serialize import serialize_doc
from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ReturnDocument
from passlib.context import CryptContext
from fastapi import HTTPException, status
from app.services.email_service import email_service


if settings.USE_MONGODB:
    from app.db.database import user_collection
else:
    from app.db.json_storage import json_storage

class UserService: 
    async def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        if settings.USE_MONGODB:
            user = user_collection.find_one({"_id": ObjectId(user_id)}, {"password": 0}) ## exclude sensitive field at DB level
            if user:
                return serialize_doc(user)
                
        
            else:
                user = json_storage.get_user(user_id)
                if user:
                    user.pop("password", None)
                return user
        
    
    
    async def get_user_by_email(self, email: str) -> Optional[Dict]: #admin use only
        if settings.USE_MONGODB:
            user = user_collection.find_one({"email": email})
            if user:
                user = serialize_doc(user)
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            user = next((u for u in users if u.get("email") == email), None)
        
        if user and "hashed_password" in user:
            user = user.copy()
            user.pop("hashed_password", None)
        return user
    
    async def get_all_users(self):  # admins only
      users = []

      async for user in user_collection.find({}, {"password": 0}):
        users.append(serialize_doc(user))

      return users

    from datetime import datetime

    async def soft_delete_user(self, user_id: str) -> bool:
      result = await user_collection.update_one(
        {"_id": user_id, "is_deleted": {"$ne": True}}, #“Find the user whose _id equals user_id and whose is_deleted is not already True”

        {
            "$set": {
                "is_deleted": True, #Sets is_deleted to True
                "deleted_at": datetime.utcnow() #Stores the exact deletion time
            }
        }
    )
      return result.modified_count == 1 #Number of documents actually changed,User exists & not deleted==1

    
    async def update_user(self, user_id: str, update_data: dict) -> Optional[Dict]:
        # Handle email update separately (needs validation)

    # Allow only these fields
     allowed_fields = {"first_name", "last_name", "email"}

     filtered_data = {
        key: value
        for key, value in update_data.items()
        if key in allowed_fields
    }

     if not filtered_data:
        return None

    # Email update requires extra validation
     if "email" in filtered_data:
        existing = await self.get_user_by_email(filtered_data["email"])
        if existing and existing["id"] != user_id:
            raise ValueError("Email already taken")

        # Email must be re-verified
        filtered_data["email_verified"] = False

     updated_user = await user_collection.find_one_and_update(
        {"_id": user_id},
        {"$set": filtered_data},
        return_document=True
    )

     if not updated_user:
        return None

     return serialize_doc(updated_user)
    


            
    
    async def change_password(self, user_id: str, current_password: str, new_password: str) -> bool:
        if settings.USE_MONGODB:
            user_with_password = user_collection.find_one({"_id": user_id})
            if user_with_password:
                user_with_password["id"] = user_with_password.pop("_id")
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            user_with_password = next((u for u in users if u.get("id") == user_id), None)
        
        if not user_with_password or not verify_password(current_password, user_with_password.get("hashed_password")):
            raise ValueError("Current password is incorrect")
        
        if settings.USE_MONGODB:
            user_collection.update_one(
                {"_id": user_id},
                {"$set": {"hashed_password": get_password_hash(new_password)}}
            )
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            user_index = next((i for i, u in enumerate(users) if u.get("id") == user_id), None)
            if user_index is not None:
                users[user_index]["hashed_password"] = get_password_hash(new_password)
                data["users"] = users
                json_storage._save_data(data)
        
        return True
    async def update_notification( self, user_id: str, enabled:bool):
        if settings.USE_MONGODB:
            user_collection.update_one(
                {
                    '_id': user_id
                    "$set":{"notifications": enabled}
                }
            user= user_collection.find_one({"_id":user_id})
             return serialize_doc(user)
            )
            
import secrets
 # this is a 4-character code
async def generate_verification_code(self, email: str) -> str:
     return {
        "code": str(secrets.randbelow(9000) + 1000),  # 4-digit
        "expires_at": datetime.utcnow() + timedelta(minutes=10) #10-minute expiry
    }

user_service = UserService()


# AUTH service 
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto") #for password hashing

#signup
async def signup(self, user_signup):
    existing= await user_collection.find_one({"email": user_signup.email})
    if existing:
        raise  HTTPException(status_code=400, detail="Email already registered")
    code= self.generate_verification_code(user_signup.email)
    user = {
            "email": user_signup.email,
            "password": pwd_context.hash(user_signup.password),
            "first_name": user_signup.first_name,
            "last_name": user_signup.last_name,
            "email_verified": False,
            "signup_code": code,
            "created_at": datetime.utcnow()
        }
    await user_collection.insert_one(user)

    await email_service.send_verification_code(
    user_signup.email,
    code
)
#verify signup
async def verify_signup_email(self, email: str, code: str):
        user = await user_collection.find_one({"email": email})
        if not user or user.get("signup_code") != code:
            raise HTTPException(status_code=400, detail="Invalid verification code")

        await user_collection.update_one(
            {"_id": user["_id"]},
            {
                "$set": {"email_verified": True},
                "$unset": {"signup_code": ""} #is used to completely remove the signup_code field from the document after it is no longer needed.
            }                                 #It cannot be reused, It cannot be accidentally matched again
        )


 #Login
 
async def login(self, email: str, password: str):
        user = await user_collection.find_one({"email": email})
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")

        if not pwd_context.verify(password, user["password"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        if not user.get("email_verified"):
            raise HTTPException(status_code=403, detail="Email not verified")

        token = create_access_token({"sub": str(user["_id"])})
        return {
            "access_token": token,
            "token_type": "bearer"
        }
#forgot password->send reset code
async def send_reset_code(self, email: str):
       user= await user_collection.find_one({"email": email})
       if not user:
           raise HTTPException(status_code=404, detail="User not found")
       code= self.generate_verification_code(email)
       await user_collection.update_one(
           {"_id": user["id"]},
           {"$set": {"reset_code": code,  "reset_code_used": False}}
       )
       await email_service.send_password_reset_code(email, code)

#verify reset code

from fastapi import HTTPException

async def verify_reset_code(self, email: str, code: str):
    user = await user_collection.find_one({
        "email": email,
        "reset_code": code,
        "reset_code_used": False
    })

    if not user:
        raise HTTPException(status_code=400, detail="Invalid verification code")

    await user_collection.update_one(
        {"_id": user["_id"]},
        {"$set": {"reset_code_used": True}}
    )

    return {"message": "Code verified"}

#Reset password
async def reset_password(self, email:str, new_password:str):
    user= await user_collection.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await user_collection.update_one(
        {"_id": user["id"]},
        {
            "$set": {"password": pwd_context.hash(new_password)},
        "$unset": {"reset_code":"" }
        }
    )
    
