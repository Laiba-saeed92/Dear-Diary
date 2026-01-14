#This service reads from entry_collection in database.py wont duplicate db logic
from datetime import datetime, timedelta #timedelta → calculate yesterday ,datetime → get current date/time
from typing import List, Optional, Dict
from bson import ObjectId
from fastapi import HTTPException
from app.db import conversation_collection, chat_collection
from app.utils.serialize import serialize_doc, deserialize_doc 
MAX_TITLE_LENGTH = 50
class ConversationService:

    @staticmethod
    def create(user_id: str) -> str: #will return a string  conversation_id=string
        """it will create a new conversation"""
        if initial_title:
            title = initial_title.strip()[:MAX_TITLE_LENGTH]
        else:
            title = "New Chat"
        try:
            doc = {
                "user_id": user_id,
                "title": "New Chat",
                "created_at": datetime.utcnow()
            }
            result = conversation_collection.insert_one(doc)
            return str(result.inserted_id)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to create conversation: {str(e)}")


    
    @staticmethod
    def get_all(user_id: str):
        """Get all conversations for a user"""
        try:
            convos = conversation_collection.find({"user_id": user_id}).sort("created_at", -1)
            conversations = []
            for c in convos:
                conversations.append(serialize_doc(c))  # serialize_doc() will convert ObjectId -> str 
            return conversations
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to fetch conversations: {str(e)}")
        
    
    @staticmethod
    def rename(conversation_id: str, user_id: str, title: str):
        """Rename a conversation"""
        try:
            result = conversation_collection.update_one(
                {"_id": ObjectId(conversation_id), "user_id": user_id},
                {"$set": {"title": title}}
            )
            if result.matched_count == 0:
                raise HTTPException(status_code=404, detail="Conversation not found")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Sorry failed to rename conversation: {str(e)}")
        
        
    @staticmethod
    def delete(conversation_id: str, user_id: str):
        """Delete a conversation and its chats
        
        """
        try:
            result = conversation_collection.delete_one({
                "_id": ObjectId(conversation_id),
                "user_id": user_id
            })
            if result.deleted_count == 0:
                raise HTTPException(status_code=404, detail="Conversation not found")

            # Delete all chats belonging to this conversation
            chat_collection.delete_many({"conversation_id": conversation_id})
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to delete conversation: {str(e)}")

    
    






















'''class HistoryService:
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
        return memories'''
        
   
    

        
    
    
        
    

