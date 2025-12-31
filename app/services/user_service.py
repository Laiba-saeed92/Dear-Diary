from typing import Optional, Dict
from datetime import datetime, timedelta
import uuid
import secrets
from app.core.config import settings
from app.core.security import verify_password, get_password_hash

# Import storage based on config
if settings.USE_MONGODB:
    from app.db.database import mongodb_storage as storage_backend
else:
    from app.db.json_storage import json_storage as storage_backend
    from app.db.json_storage import json_storage

from app.utils.serialize import serialize_doc

class UserService:
    async def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        """Get user by ID"""

        if settings.USE_MONGODB:
            user = await storage_backend.get_user(user_id)

            if user:
                user = serialize_doc(user)   #here (Mongo ->JSON)

        else:
            user = storage_backend.get_user(user_id)  # we know JSON needs no serialization
        # Remove sensitive data
        if user:
            user = user.copy()
            user.pop("hashed_password", None)

        return user

    
    async def get_user_by_username(self, username: str) -> Optional[Dict]:
        """Get user by username"""
        if settings.USE_MONGODB:
            user = await storage_backend.get_user_by_field("username", username)
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            user = next((u for u in users if u.get("username") == username), None)
        
        if user and "hashed_password" in user:
            user = user.copy()
            user.pop("hashed_password", None)
        return user
    
    async def get_user_by_email(self, email: str) -> Optional[Dict]:
        """Get user by email"""
        if settings.USE_MONGODB:
            user = await storage_backend.get_user_by_field("email", email)
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            user = next((u for u in users if u.get("email") == email), None)
        
        if user and "hashed_password" in user:
            user = user.copy()
            user.pop("hashed_password", None)
        return user
    
    async def create_user(self, user_data: Dict) -> Dict:
        """Create a new user"""
        # Check if username exists
        existing_username = await self.get_user_by_username(user_data["username"])
        if existing_username:
            raise ValueError("Username already exists")
        
        # Check if email exists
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
            created_user = await storage_backend.create_user(user)
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            users.append(user)
            data["users"] = users
            json_storage._save_data(data)
            created_user = user
        
        # Return user without password
        user_response = created_user.copy()
        user_response.pop("hashed_password", None)
        return user_response
    
    async def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """Authenticate user with username and password"""
        if settings.USE_MONGODB:
            user = await storage_backend.get_user_by_field("username", username)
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
        return user_dict
    
    async def update_user(self, user_id: str, user_data: Dict) -> Optional[Dict]:
        """Update user profile"""
        if settings.USE_MONGODB:
            updated_user = await storage_backend.update_user(user_id, user_data)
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
            
            users[user_index] = user
            data["users"] = users
            json_storage._save_data(data)
            updated_user = user
        
        if updated_user:
            user_response = updated_user.copy()
            user_response.pop("hashed_password", None)
            return user_response
        return None
    
    async def change_password(self, user_id: str, current_password: str, new_password: str) -> bool:
        """Change user password"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False
        
        # Get user with password for verification
        if settings.USE_MONGODB:
            user_with_password = await storage_backend.get_user(user_id)
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            user_with_password = next((u for u in users if u.get("id") == user_id), None)
        
        if not user_with_password or not verify_password(current_password, user_with_password.get("hashed_password")):
            raise ValueError("Current password is incorrect")
        
        # Update password
        if settings.USE_MONGODB:
            await storage_backend.update_user(user_id, {"hashed_password": get_password_hash(new_password)})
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
        """Generate and store email verification code"""
        code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        
        code_data = {
            "email": email,
            "code": code,
            "type": "email_verification",
            "created_at": datetime.utcnow().isoformat() + "Z",
            "expires_at": (datetime.utcnow() + timedelta(minutes=15)).isoformat() + "Z"
        }
        
        if settings.USE_MONGODB:
            await storage_backend.create_verification_code(code_data)
        else:
            data = json_storage._load_data()
            if "verification_codes" not in data:
                data["verification_codes"] = []
            codes = data["verification_codes"]
            codes = [c for c in codes if c.get("email") != email or c.get("type") != "email_verification"]
            codes.append(code_data)
            data["verification_codes"] = codes
            json_storage._save_data(data)
        
        return code
    
    async def verify_email_code(self, email: str, code: str) -> bool:
        """Verify email verification code"""
        if settings.USE_MONGODB:
            verification = await storage_backend.get_verification_code(email, code, "email_verification")
        else:
            data = json_storage._load_data()
            codes = data.get("verification_codes", [])
            verification = next((c for c in codes if c.get("email") == email and c.get("code") == code and c.get("type") == "email_verification"), None)
        
        if not verification:
            return False
        
        expires_at = datetime.fromisoformat(verification["expires_at"].replace("Z", "+00:00"))
        if datetime.utcnow().replace(tzinfo=expires_at.tzinfo) > expires_at:
            return False
        
        # Mark email as verified
        user = await self.get_user_by_email(email)
        if user:
            if settings.USE_MONGODB:
                await storage_backend.update_user(user["id"], {"email_verified": True})
            else:
                data = json_storage._load_data()
                users = data.get("users", [])
                user_index = next((i for i, u in enumerate(users) if u.get("id") == user["id"]), None)
                if user_index is not None:
                    users[user_index]["email_verified"] = True
                    data["users"] = users
                    json_storage._save_data(data)
        
        # Delete used code
        if settings.USE_MONGODB:
            await storage_backend.delete_verification_code(email, "email_verification")
        else:
            data = json_storage._load_data()
            codes = data.get("verification_codes", [])
            data["verification_codes"] = [c for c in codes if c.get("email") != email or c.get("type") != "email_verification"]
            json_storage._save_data(data)
        
        return True
    
    async def generate_password_reset_code(self, email: str) -> str:
        """Generate and store password reset code"""
        code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        
        code_data = {
            "email": email,
            "code": code,
            "type": "password_reset",
            "created_at": datetime.utcnow().isoformat() + "Z",
            "expires_at": (datetime.utcnow() + timedelta(minutes=15)).isoformat() + "Z"
        }
        
        if settings.USE_MONGODB:
            await storage_backend.create_verification_code(code_data)
        else:
            data = json_storage._load_data()
            if "verification_codes" not in data:
                data["verification_codes"] = []
            codes = data["verification_codes"]
            codes = [c for c in codes if c.get("email") != email or c.get("type") != "password_reset"]
            codes.append(code_data)
            data["verification_codes"] = codes
            json_storage._save_data(data)
        
        return code
    
    async def verify_password_reset_code(self, email: str, code: str) -> bool:
        """Verify password reset code"""
        if settings.USE_MONGODB:
            verification = await storage_backend.get_verification_code(email, code, "password_reset")
        else:
            data = json_storage._load_data()
            codes = data.get("verification_codes", [])
            verification = next((c for c in codes if c.get("email") == email and c.get("code") == code and c.get("type") == "password_reset"), None)
        
        if not verification:
            return False
        
        expires_at = datetime.fromisoformat(verification["expires_at"].replace("Z", "+00:00"))
        if datetime.utcnow().replace(tzinfo=expires_at.tzinfo) > expires_at:
            return False
        
        return True
    
    async def reset_password(self, email: str, code: str, new_password: str) -> bool:
        """Reset password using verification code"""
        if not await self.verify_password_reset_code(email, code):
            return False
        
        user = await self.get_user_by_email(email)
        if not user:
            return False
        
        # Update password
        if settings.USE_MONGODB:
            await storage_backend.update_user(user["id"], {"hashed_password": get_password_hash(new_password)})
        else:
            data = json_storage._load_data()
            users = data.get("users", [])
            user_index = next((i for i, u in enumerate(users) if u.get("id") == user["id"]), None)
            if user_index is not None:
                users[user_index]["hashed_password"] = get_password_hash(new_password)
                data["users"] = users
                json_storage._save_data(data)
        
        # Delete used code
        if settings.USE_MONGODB:
            await storage_backend.delete_verification_code(email, "password_reset")
        else:
            data = json_storage._load_data()
            codes = data.get("verification_codes", [])
            data["verification_codes"] = [c for c in codes if c.get("email") != email or c.get("type") != "password_reset"]
            json_storage._save_data(data)
        
        return True

user_service = UserService()