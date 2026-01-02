from typing import List, Dict, Optional
from datetime import datetime, timedelta
import uuid
from app.core.config import settings
#from app.services.history_service import history_service
#from app.services.assistant_service import assistant_service

if settings.USE_MONGODB:
    from app.db.database import entry_collection
else:
    from app.db.json_storage import json_storage

class DiaryService:
    def _is_within_24_hours(self, entry_timestamp: str) -> bool:
        try:
            entry_time = datetime.fromisoformat(entry_timestamp.replace("Z", "+00:00"))
            now = datetime.utcnow().replace(tzinfo=entry_time.tzinfo)
            return (now - entry_time) <= timedelta(hours=24)
        except:
            return False
    
    async def create_entry(self, user_id: str, entry_data: Dict) -> Dict:
        entry_id = f"entry_{uuid.uuid4().hex[:8]}"
        now = datetime.utcnow().isoformat() + "Z"
        
        entry = {
            "id": entry_id,
            "user_id": user_id,
            "title": entry_data.get("title", ""),
            "content": entry_data.get("content", ""),
            "date": datetime.utcnow().strftime("%Y-%m-%d"),
            "timestamp": now,
            "mood": entry_data.get("mood"),
            "tags": entry_data.get("tags", []),
            "voice_file_path": entry_data.get("voice_file_path"),
            "transcription": entry_data.get("transcription"),
            "has_voice": entry_data.get("has_voice", False)
        }
        
        if settings.USE_MONGODB:
            entry["_id"] = entry.pop("id")
            entry_collection.insert_one(entry)
            entry["id"] = entry.pop("_id")
            created_entry = entry
        else:
            created_entry = json_storage.create_entry(entry)
        
        '''try:
            text_for_embedding = f"{entry.get('title', '')} {entry.get('content', '')}"
            await assistant_service.create_entry_embedding(entry_id, text_for_embedding)
        except:
            pass'''
        
        #await history_service.create_history_entry(user_id, "created", entry_id)
        #return created_entry
    
    async def get_user_entries(
        self, user_id: str, skip: int = 0, limit: int = 100,
        date_from: Optional[str] = None, date_to: Optional[str] = None,
        mood: Optional[str] = None, tags: Optional[List[str]] = None
    ) -> List[Dict]:
        if settings.USE_MONGODB:
            entries = list(entry_collection.find({"user_id": user_id}).sort("timestamp", -1))
            for entry in entries:
                entry["id"] = entry.pop("_id")
        else:
            entries = json_storage.get_entries_by_user(user_id)
        
        filtered_entries = entries
        
        if date_from:
            filtered_entries = [e for e in filtered_entries if e.get("date") >= date_from]
        if date_to:
            filtered_entries = [e for e in filtered_entries if e.get("date") <= date_to]
        if mood:
            filtered_entries = [e for e in filtered_entries if e.get("mood") == mood]
        if tags:
            filtered_entries = [e for e in filtered_entries if any(tag in e.get("tags", []) for tag in tags)]
        
        filtered_entries.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return filtered_entries[skip:skip+limit]
    
    async def get_entry(self, entry_id: str) -> Optional[Dict]:
        if settings.USE_MONGODB:
            entry = entry_collection.find_one({"_id": entry_id})
            if entry:
                entry["id"] = entry.pop("_id")
        else:
            entry = json_storage.get_entry_by_id(entry_id)
        
        #if entry:
            #await history_service.create_history_entry(entry["user_id"], "viewed", entry_id)
        #return entry
    
    async def can_modify_entry(self, entry_id: str) -> tuple[bool, Optional[str]]:
        if settings.USE_MONGODB:
            entry = entry_collection.find_one({"_id": entry_id})
            if entry:
                entry["id"] = entry.pop("_id")
        else:
            entry = json_storage.get_entry_by_id(entry_id)
        
        if not entry:
            return False, "Entry not found"
        
        if not self._is_within_24_hours(entry.get("timestamp", "")):
            entry_time = datetime.fromisoformat(entry.get("timestamp", "").replace("Z", "+00:00"))
            return False, f"Entry can only be modified within 24 hours of creation. Entry was created on {entry_time.strftime('%Y-%m-%d %H:%M:%S')}"
        
        return True, None
    
    async def update_entry(self, entry_id: str, entry_data: Dict) -> Optional[Dict]:
        if settings.USE_MONGODB:
            existing = entry_collection.find_one({"_id": entry_id})
            if existing:
                existing["id"] = existing.pop("_id")
        else:
            existing = json_storage.get_entry_by_id(entry_id)
        
        if not existing:
            return None
        
        # Check if within 24 hours
        can_modify, error_message = await self.can_modify_entry(entry_id)
        if not can_modify:
            raise ValueError(error_message)
        
        # Update fields
        for key, value in entry_data.items():
            if value is not None:
                existing[key] = value
        
        if settings.USE_MONGODB:
            entry_collection.update_one(
                {"_id": entry_id},
                {"$set": existing}
            )
            updated = existing
        else:
            updated = json_storage.update_entry(entry_id, existing)
        
        '''if updated and ("content" in entry_data or "title" in entry_data):
            try:
                text_for_embedding = f"{updated.get('title', '')} {updated.get('content', '')}"
                await assistant_service.create_entry_embedding(entry_id, text_for_embedding)
            except:
                pass'''
        
        #if updated:
            #await history_service.create_history_entry(existing["user_id"], "updated", entry_id)
        #return updated
    
    async def delete_entry(self, entry_id: str) -> bool:
        if settings.USE_MONGODB:
            existing = entry_collection.find_one({"_id": entry_id})
            if existing:
                existing["id"] = existing.pop("_id")
        else:
            existing = json_storage.get_entry_by_id(entry_id)
        
        if not existing:
            return False
        
        # Check if within 24 hours
        can_modify, error_message = await self.can_modify_entry(entry_id)
        if not can_modify:
            raise ValueError(error_message)
        
        user_id = existing["user_id"]
        
        if settings.USE_MONGODB:
            result = entry_collection.delete_one({"_id": entry_id})
            deleted = result.deleted_count > 0
        else:
            deleted = json_storage.delete_entry(entry_id)
        
        try:
            from app.AI.embeddings import embeddings_service
            await embeddings_service.delete_embedding(entry_id)
        except:
            pass
        
        #if deleted:
           # await history_service.create_history_entry(user_id, "deleted", entry_id)
        #return deleted
    
    async def get_entry_by_date(self, user_id: str, date: str) -> Optional[Dict]:
        if settings.USE_MONGODB:
            entry = entry_collection.find_one({"user_id": user_id, "date": date})
            if entry:
                entry["id"] = entry.pop("_id")
        else:
            entries = json_storage.get_entries_by_user(user_id)
            entry = next((e for e in entries if e.get("date") == date), None)
        return entry
    
    async def get_entry_count(self, user_id: str) -> int:
        if settings.USE_MONGODB:
            count = entry_collection.count_documents({"user_id": user_id})
        else:
            entries = json_storage.get_entries_by_user(user_id)
            count = len(entries)
        return count
    
    async def get_entry_modifiable_status(self, entry_id: str) -> Dict:
        if settings.USE_MONGODB:
            entry = entry_collection.find_one({"_id": entry_id})
            if entry:
                entry["id"] = entry.pop("_id")
        else:
            entry = json_storage.get_entry_by_id(entry_id)
        
        if not entry:
            return {"can_modify": False, "message": "Entry not found"}
        
        can_modify = self._is_within_24_hours(entry.get("timestamp", ""))
        entry_time = datetime.fromisoformat(entry.get("timestamp", "").replace("Z", "+00:00"))
        hours_since_creation = (datetime.utcnow().replace(tzinfo=entry_time.tzinfo) - entry_time).total_seconds() / 3600
        
        return {
            "can_modify": can_modify,
            "created_at": entry.get("timestamp"),
            "hours_since_creation": round(hours_since_creation, 2),
            "message": "Entry can be modified" if can_modify else f"Entry can only be modified within 24 hours of creation. {round(24 - hours_since_creation, 2)} hours have passed."
        }

diary_service = DiaryService()