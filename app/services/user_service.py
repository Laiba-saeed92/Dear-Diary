from typing import Optional, Dict
from datetime import datetime, timedelta
import uuid
import secrets
from app.core.config import settings
from app.core.security import verify_password, get_password_hash
from app.utils.serialize import serialize_doc

if settings.USE_MONGODB:
    from app.db.database import user_collection
else:
    from app.db.json_storage import json_storage

class UserService: 
    async def get_user_by_id(self, user_id: str) -> Optional[Dict]:# these methods are for admin use only
        if settings.USE_MONGODB:
            user = user_collection.find_one({"_id": user_id})
            if user:
                user = serialize_doc(user)
        else:
            user = json_storage.get_user(user_id)
        
        if user and "hashed_password" in user:
            user = user.copy()
            user.pop("hashed_password", None)
        return user
    
    async def get_user_by_username(self, username: str) -> Optional[Dict]: #for admin use only
        if settings.USE_MONGODB:
            user = user_collection.find_one({"username": username})
            if user:
                user = serialize_doc(user)
                
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            user = next((u for u in users if u.get("username") == username), None)
        
        if user and "hashed_password" in user:
            user = user.copy()
            user.pop("hashed_password", None)
        return user
    
    async def get_user_by_email(self, email: str) -> Optional[Dict]:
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
    
    '''async def create_user(self, user_data: Dict) -> Dict:
        existing_username = await self.get_user_by_username(user_data["username"])
        if existing_username:
            raise ValueError("Username already exists")
        
        existing_email = await self.get_user_by_email(user_data["email"])
        if existing_email:
            raise ValueError("Email already exists")
        
        user_id = f"user_{uuid.uuid4().hex[:8]}"
        hashed_password = get_password_hash(user_data["password"])
        now = datetime.utcnow().isoformat() + "Z"
        
        user = {
            "id": user_id,
            "username": user_data["username"],
            "email": user_data["email"],
            "full_name": user_data.get("full_name"),
            "created_at": now,
            "hashed_password": hashed_password,
            "is_active": True,
            "email_verified": False
        }
        
        if settings.USE_MONGODB:
            user["_id"] = user.pop("id")
            user_collection.insert_one(user)
            user["id"] = user.pop("_id")
            created_user = user
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            users.append(user)
            data["users"] = users
            json_storage._save_data(data)
            created_user = user
        
        user_response = created_user.copy()
        user_response.pop("hashed_password", None)
        return user_response
    
    async def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        if settings.USE_MONGODB:
            user = user_collection.find_one({"username": username})
            if user:
                user = serialize_doc(user)
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            user = next((u for u in users if u.get("username") == username), None)
        
        if not user or "hashed_password" not in user:
            return None
        
        if not verify_password(password, user["hashed_password"]):
            return None
        
        user_dict = user.copy()
        user_dict.pop("hashed_password")
        return user_dict''' # auth service  
    
    async def update_user(self, user_id: str, user_data: Dict) -> Optional[Dict]:
        if settings.USE_MONGODB:
            result = user_collection.find_one_and_update(
                {"_id": user_id},
                {"$set": user_data},
                return_document=True
            )
            if result:
                result["id"] = result.pop("_id")
                updated_user = result
            else:
                updated_user = None
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            user_index = next((i for i, u in enumerate(users) if u.get("id") == user_id), None)
            if user_index is None:
                return None
            
            user = users[user_index].copy()
            if "username" in user_data and user_data["username"] != user.get("username"):
                existing = await self.get_user_by_username(user_data["username"])
                if existing:
                    raise ValueError("Username already taken")
                user["username"] = user_data["username"]
            
            if "email" in user_data and user_data["email"] != user.get("email"):
                existing = await self.get_user_by_email(user_data["email"])
                if existing:
                    raise ValueError("Email already taken")
                user["email"] = user_data["email"]
                user["email_verified"] = False
            
            if "full_name" in user_data:
                user["full_name"] = user_data["full_name"]
            
            from pymongo import ReturnDocument

            updated_user = user_collection.find_one_and_update(
    {"_id": user_id},          # find the user
    {"$set": user_data},       # update fields
    return_document=ReturnDocument.AFTER
)

            if updated_user:
              user_response = updated_user.copy()
              user_response.pop("hashed_password", None)
              return user_response
              return None
    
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
    async def generate_verification_code(self, email: str) -> str:
        """
        Generate email verification code
        For now this only generates the code.
        Later you should store it with expiry.
        """
        return secrets.token_hex(3)  # this is a 6-character code

user_service = UserService()