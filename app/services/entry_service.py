from typing import List, Dict, Optional
from datetime import datetime, timedelta
import uuid
from app.core.config import settings
from app.models import entry
from app.utils.serialize import serialize_doc , deserialize_doc
#from app.services.assistant_service import assistant_service
from app.db.database import entry_collection, user_collection, entry_collection
from app.db.json_storage import json_storage
from bson import ObjectId
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from typing import Optional, Tuple
from app.utils.embeddings import EmbeddingService
from app.utils.text_chunker import chunk_text  
from app.services.vector_service import VectorService
import math
from pymongo import ReturnDocument
from app.services.streak_service import update_user_streak
#from app.services.vector_service import normalize_metadata



class DiaryService:
 

    def _is_within_24_hours(self, entry_timestamp: str) -> bool:
        try:
        # Parse string timestamp to aware UTC datetime
            created_at = datetime.fromisoformat(entry_timestamp.replace("Z", "+00:00"))

        # Get current UTC time as aware datetime
            now = datetime.now(timezone.utc)

        # Check if difference is <= 24 hours
            return now - created_at <= timedelta(hours=24)

        except Exception as e:
            print("Error in _is_within_24_hours:", e)
            return False
    
    @staticmethod
    def get_total_entries(user_id: str) -> int:
        return entry_collection.count_documents({
            "user_id": user_id
        })

    @staticmethod
    def get_total_entries_this_month(user_id: str) -> int:
        now = datetime.utcnow()
        start_month = datetime(now.year, now.month, 1).isoformat() + "Z"

        return entry_collection.count_documents({
            "user_id": user_id,
            "created_at": {"$gte": start_month}
        })
    
    async def create_entry(self, user_id: str, entry_data: Dict) -> Dict:
        #entry_id = f"entry_{uuid.uuid4().hex[:8]}"   #takes the first 8 characters of that hex string
        now = datetime.utcnow().isoformat() + "Z"       
        if not entry_data["mood"] or not entry_data["emoji"]:
            raise HTTPException(status_code=400, detail="Mood and Emoji are required")#gets the current UTC date and time.
        
        entry = {
            
            "user_id": user_id,
            "title": entry_data.get("title", ""),
            "content": entry_data.get("content", ""),
            "created_at": now,
            "updated_at":now,
            "mood": entry_data.get("mood"),
            "emoji": entry_data.get("emoji"),
            "voice_file_path": entry_data.get("voice_file_path"),
            "transcription": entry_data.get("transcription"),
            "has_voice": entry_data.get("has_voice", False)
        }
        
        if settings.USE_MONGODB:
            # Convert id -> _id before inserting
            #entry_to_insert = deserialize_doc(entry)

            #Insert into MongoDB
          result = entry_collection.insert_one(entry)
          entry_id = str(result.inserted_id)  # <-- this is just the ID string

            #Serialize for returning (optional)
          created_entry = serialize_doc(entry_collection.find_one({"_id": result.inserted_id}))
        
          
          
          # STREAK UPDATE START 

          user = user_collection.find_one({"_id": ObjectId(user_id)})

          updated_user = update_user_streak(user)

          user_collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {
                "current_streak": updated_user["current_streak"],
                "longest_streak": updated_user["longest_streak"],
                "last_entry_date": updated_user["last_entry_date"]
            }}
        )

        #  STREAK UPDATE END

        else:
          created_entry = json_storage.create_entry(entry)

        print("Entry content length:", len(entry["content"] or ""))
        # Chunk content and embed
        chunks = chunk_text(entry["content"])
        for i, chunk in enumerate(chunks):
            print(f" Embedding chunk {i}, length={len(chunk)}")
            embedding = await EmbeddingService.embed(chunk)
            print(" Got embedding, size:", len(embedding))
            await VectorService.add_embeddings(
                embedding=embedding,
                text=chunk,
                user_id=str(user_id),
                entry_id=str(entry_id),
                chunk_index=i 
            )

            
        return created_entry
        
        
    
    def get_user_entries_raw(self, user_id: str,limit: int = 50):
        """
        Fetch RAW (non-serialized) entries for insights / analytics
        """
        return list(entry_collection.find({
            "user_id": user_id
        }))
  
        
        
    
    def get_user_entries(
        self, user_id: str, page: int = 0, limit: int = 10,
        date_from: Optional[str] = None, date_to: Optional[str] = None,
        mood: Optional[str] = None,
        emoji: Optional[str] = None,
        search: Optional[str] = None
    ):
        """
        Get paginated diary entries for a user.
        Filters: date_from, date_to, mood, emoji
        Returns a dictionary:
        {
            "page": int,
            "limit": int,
            "total": int,
            "totalPages": int,
            "data": List[Dict]
         }
         """

    # sanitize page & limit
        page = max(page, 1)
        limit = min(max(limit, 1), 50)
        skip = (page - 1) * limit

    # Build MongoDB query
        query = {"user_id": user_id}
        
        # Add search filter if provided
        if search:
           query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"content": {"$regex": search, "$options": "i"}},
            {"mood": {"$regex": search, "$options": "i"}}
        ]

        if date_from or date_to:
            query["timestamp"] = {}
            if date_from:
                query["timestamp"]["$gte"] = date_from
            if date_to:
                query["timestamp"]["$lte"] = date_to

        if mood:
            query["mood"] = mood

        if emoji:
            query["emoji"] = emoji

    # Fetch entries from MongoDB
        cursor = (
            entry_collection
            .find(query)
            .sort("timestamp", -1)  # latest entries first
            .skip(skip)
            .limit(limit)
         )

        total = entry_collection.count_documents(query)

        return {
         "page": page,
         "limit": limit,
         "total": total,
         "totalPages": math.ceil(total / limit),
         "data": [serialize_doc(entry) for entry in cursor]
         }
        # return [serialize_doc(entry) for entry in cursor]
    
    
    
    
    
    async def get_entry(self, entry_id: str) -> Optional[Dict]:
        print("Fetching entry with ID:", entry_id)
        if not ObjectId.is_valid(entry_id):
         return None
        if settings.USE_MONGODB:
            entry = entry_collection.find_one({"_id":ObjectId( entry_id)})
            print("Fetched entry from DB:", entry)
            if entry:
                entry = serialize_doc(entry)
                print("Fetched entry:", entry)
                return entry
            else:
                return None
        else:
            entry = json_storage.get_entry_by_id(entry_id)
        
    

    def can_modify_entry(self, entry_id: str) -> Tuple[bool, Optional[str]]:
        if settings.USE_MONGODB:
            entry = entry_collection.find_one({"_id": ObjectId(entry_id)})
        else:
            entry = json_storage.get_entry_by_id(entry_id)

        if entry:
            entry = serialize_doc(entry)

        if not entry:
            return False, "Entry not found"

        created_at = entry.get("created_at")

        # Ensure created_at is aware datetime in UTC
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        elif created_at.tzinfo is None:
            # if naive, assume UTC
            created_at = created_at.replace(tzinfo=timezone.utc)

        # Check 24-hour window
        now = datetime.now(timezone.utc)
        if now - created_at > timedelta(hours=24):
            return False, (
                "Entry can only be modified within 24 hours of creation. "
                f"Entry was created on {created_at.strftime('%Y-%m-%d %H:%M:%S')}"
            )

        return True, None


    
    async def update_entry(self, entry_id: str, entry_data: Dict) -> Optional[Dict]:
        if settings.USE_MONGODB:
            existing = entry_collection.find_one({"_id": ObjectId(entry_id)})
            if existing:
                 existing = serialize_doc(existing)
        else:
            existing = json_storage.get_entry_by_id(entry_id)

        if not existing:
            return None

    # Check if within 24 hours
        can_modify, error_message = self.can_modify_entry(entry_id)
        if not can_modify:
            raise ValueError(error_message)

    # Update entry in DB
        if settings.USE_MONGODB:
            updated_entry = entry_collection.find_one_and_update(
            {"_id": ObjectId(entry_id)},
            {"$set": entry_data},
            return_document=ReturnDocument.AFTER
        )
            updated_entry = serialize_doc(updated_entry)
        else:
            updated_entry = json_storage.update_entry(entry_id, entry_data)

    
    # Delete old embeddings for this entry
        VectorService.delete_embeddings(user_id=str(updated_entry["user_id"]), entry_id=str(entry_id))

    # Chunk content and create new embeddings
        #content = updated_entry.get("content", "")
        #chunks = chunk_text(content)
        
        for i, chunk in enumerate(chunk_text(updated_entry["content"])):
            embedding = await EmbeddingService.embed(chunk)
            if embedding is None:
                print(f"Failed to embed chunk {i}")
                continue
            await VectorService.add_embeddings(
                 embedding=embedding,
                 text=chunk,
                 user_id=str(updated_entry["user_id"]),
                 entry_id=str(entry_id),
                 chunk_index=i
        )

        return updated_entry

        
        '''if updated and ("content" in entry_data or "title" in entry_data):
            try:
                text_for_embedding = f"{updated.get('title', '')} {updated.get('content', '')}"
                await assistant_service.create_entry_embedding(entry_id, text_for_embedding)
            except:
                pass'''
        
    
    
    def delete_entry(self, entry_id: str, user_id:str) -> bool:
        if settings.USE_MONGODB:
            existing = entry_collection.find_one({"_id": ObjectId(entry_id),"user_id": user_id})
            if existing:
                existing = serialize_doc(existing)
        else:
            existing = json_storage.get_entry_by_id(entry_id)
        
        if not existing:
                #return False
            raise HTTPException(status_code=404, detail="Entry not found")
        
         # Check ownership
        if existing["user_id"] != user_id:
            raise HTTPException(status_code=403, detail="You cannot delete this entry")
        #24 hour rule check, if we can delete entry within 24 hours
        can_modify_entry , error_message = self.can_modify_entry(entry_id)
        if not can_modify_entry:
            raise HTTPException(
            status_code=403,
            detail=error_message
            )
        
        if settings.USE_MONGODB:
            result = entry_collection.delete_one({"_id": ObjectId(entry_id),"user_id": user_id})
            deleted = result.deleted_count > 0
        else:
            deleted = json_storage.delete_entry(entry_id)
        if not deleted:
            raise HTTPException(status_code=400, detail="Failed to delete entry")

        return True

        

        
        

    '''async def get_entry_by_date(self, user_id: str, date: str) -> Optional[Dict]:
        if settings.USE_MONGODB:
            entry = entry_collection.find_one({"user_id": user_id, "date": date})
            if entry:
                existing = serialize_doc(existing)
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
        return count'''
    
    
    

diary_service = DiaryService()