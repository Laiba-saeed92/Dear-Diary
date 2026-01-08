#This service reads from entry_collection in database.py wont duplicate db logic
from datetime import datetime, timedelta #timedelta → calculate yesterday ,datetime → get current date/time
from typing import List, Optional, Dict
from bson import ObjectId
from app.db.database import entry_collection, history_collection
from app.db import json_storage
from app.utils.serialize import serialize_doc
from app.services.entry_service import DiaryService
from app.core.config import settings
from fastapi import HTTPException


class HistoryService:
    @staticmethod
    async def get_my_memories( user_id: str) -> Dict[str, List[dict]]:
        """Returns entries grouped by date (Today, Yesterday, Older)"""
        #Find all entries belonging to this user and sort them by created_at so the latest entries come first
        cursor= entry_collection.find({"user_id":user_id}).sort("created_at", -1) #This sorts the results before you read them "created_at" → field to sort by -1 → descending order (newest first)
        entries= cursor.to_list(length=10)
        
        today= datetime.utcnow().date()
        yesterday= today - timedelta(days=1)
        memories={
            "today":[],
            "yesterday": [],
            "older":[]
             
        }
        for entry in entries:
            entry_date= entry["created_at"].date() #Extract date part from created_at datetime
            serialized_entry= serialize_doc(entry)
            if entry_date == today:
                memories["today"].append(serialized_entry)
            elif entry_date == yesterday:
                memories["yesterday"].append(serialized_entry)
            else:
                memories["older"].append(serialized_entry)
        return memories
        
    @staticmethod
    async def get_single_memory(user_id: str, entry_id: str) -> dict:
        """Get a single memory entry by its ID for the given user"""

        if settings.USE_MONGODB:
            entry = await entry_collection.find_one({
                "_id": ObjectId(entry_id),
                "user_id": user_id
            })
        else:
            entry = json_storage.get_entry_by_id(entry_id)

        if not entry:
            raise ValueError("Memory not found")
        #Log history here
        
        await HistoryService.create_history_entry(
        user_id=user_id,
        action="viewed",
        entry_id=entry_id
    )
        return serialize_doc(entry)
       
    
    #History log service
    @staticmethod   
    async def create_history_entry(
        user_id: str,
        action: str,
        entry_id: Optional[str] = None
    ) -> None:

        if settings.USE_MONGODB:
            history_doc = await history_collection.insert_one({
                "user_id": user_id,
                "action": action,
                "entry_id": entry_id,
                "created_at": datetime.utcnow()
            })
        else:
            json_storage.save_history({
                "user_id": user_id,
                "action": action,
                "entry_id": entry_id,
                "created_at": datetime.utcnow()
            })
        
        
    @staticmethod
    async def update_memory(
        entry_id: str,
        user_id: str,
        updated_data: Dict
    ) -> dict:
        """Update a memory entry with validation and return updated entry"""

        updated_entry = await DiaryService.update_entry( #DiaryService.update_entry() already raises ValueError if entry not found or permission denied
            entry_id=entry_id,
            user_id=user_id,
            content=updated_data.get("content")
        )
        if updated_entry:
            await HistoryService.create_history_entry(user_id, "updated", entry_id) #Service logs history afterward
        return updated_entry
    

        
    @staticmethod
    
    async def delete_memory(entry_id: str, user_id: str) -> None:
        """Delete memory and log history"""

        # Delete entry (business logic)
        deleted = await DiaryService.delete_entry(
            entry_id=entry_id,
            user_id=user_id
        )
        #log history
        if deleted:
            await HistoryService.create_history_entry(user_id, "deleted", entry_id)
        return deleted
    
        
    

