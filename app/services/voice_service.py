from typing import List, Dict, Optional
from datetime import datetime
import uuid
from app.db.json_storage import json_storage
from app.services.history_service import history_service

class DiaryService:
    async def create_entry(self, user_id: str, entry_data: Dict) -> Dict:
        """Create a new diary entry"""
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
        
        created_entry = json_storage.create_entry(entry)
        # Track history
        await history_service.create_history_entry(user_id, "created", entry_id)
        return created_entry
    
    async def get_user_entries(self, user_id: str, skip: int = 0, limit: int = 100) -> List[Dict]:
        """Get all entries for a user"""
        entries = json_storage.get_entries_by_user(user_id)
        return entries[skip:skip+limit]
    
    async def get_entry(self, entry_id: str) -> Optional[Dict]:
        """Get a specific entry"""
        entry = json_storage.get_entry_by_id(entry_id)
        if entry:
            # Track view history
            await history_service.create_history_entry(
                entry["user_id"], "viewed", entry_id
            )
        return entry
    
    async def update_entry(self, entry_id: str, entry_data: Dict) -> Optional[Dict]:
        """Update an entry"""
        existing = json_storage.get_entry_by_id(entry_id)
        if not existing:
            return None
        
        existing.update({k: v for k, v in entry_data.items() if v is not None})
        updated = json_storage.update_entry(entry_id, existing)
        # Track history
        if updated:
            await history_service.create_history_entry(
                existing["user_id"], "updated", entry_id
            )
        return updated
    
    async def delete_entry(self, entry_id: str) -> bool:
        """Delete an entry"""
        existing = json_storage.get_entry_by_id(entry_id)
        if not existing:
            return False
        
        user_id = existing["user_id"]
        result = json_storage.delete_entry(entry_id)
        # Track history
        if result:
            await history_service.create_history_entry(user_id, "deleted", entry_id)
        return result

diary_service = DiaryService()