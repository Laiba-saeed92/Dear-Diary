#This service reads from entry_collection in database.py wont duplicate db logic
from datetime import datetime, timedelta #timedelta → calculate yesterday ,datetime → get current date/time
from typing import List, Optional, Dict
from bson import ObjectId
from fastapi import HTTPException
from app.db.database import conversation_collection, chat_collection
from app.utils.serialize import serialize_doc, deserialize_doc 
MAX_TITLE_LENGTH = 50

class ConversationService:
    @staticmethod
    def _generate_title_from_message(message: str) -> str:
        """
        Generate conversation title from first user message.
        """
        if not message:
            return "New Chat"

        # Option 1: limit by words
        words = message.strip().split()
        title = " ".join(words[:5])

        # Option 2: limit by characters (extra safety)
        return title[:20]

    @staticmethod
    def create(user_id: str, first_message: str) -> str: #will return a string  conversation_id=string
        """it will create a new conversation"""
        title = ConversationService._generate_title_from_message(first_message)
        
        result = conversation_collection.insert_one({
            "user_id": user_id,
            "title": title,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        })

        return str(result.inserted_id)
       

    
    @staticmethod
    def get_all(user_id: str):
        """Get all conversations for a user"""
        try:
            convos = conversation_collection.find({"user_id": user_id}).sort("created_at", -1) #This filters conversations for a specific user
            conversations = []
            for c in convos:
                doc = serialize_doc(c) #the probelm serialize_doc(c) converts Mongo _id → id, Your Pydantic response model expects conversation_id, not id
                doc["conversation_id"] = doc.pop("id")  # rename 'id' -> 'conversation_id'
                conversations.append(doc)  
            return conversations
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to fetch conversations: {str(e)}")
        
    




    @staticmethod
    def get_one(conversation_id: str, user_id: str):
        """Fetch a single conversation with all its chats"""
        try:
            conversation = conversation_collection.find_one({
                "_id": ObjectId(conversation_id),
                "user_id": user_id
            })
            if not conversation:
                raise HTTPException(status_code=404, detail="Conversation not found")

            chats_cursor = chat_collection.find({
                "conversation_id": str(conversation_id)
            }).sort("created_at", 1)  # chronological order

            chats = [serialize_doc(c) for c in chats_cursor]

            # Rename outer 'id' -> 'conversation_id'
            conversation_data = serialize_doc(conversation)
            conversation_data["conversation_id"] = conversation_data.pop("id")

            # Combine conversation + chats
            conversation_data["chats"] = chats

            return conversation_data

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to fetch conversation: {str(e)}")
        

    
    
    
    
    @staticmethod
    def rename(conversation_id: str, user_id: str, title: str):
        """Rename a conversation"""
        try:
            result = conversation_collection.update_one(
            {"_id": ObjectId(conversation_id), "user_id": user_id},
            {"$set": {
                "title": title,
                "updated_at": datetime.utcnow()
            }}
        )

            if result.matched_count == 0:
             raise HTTPException(status_code=404, detail="Conversation not found")

        except HTTPException:
      
            raise

        except Exception as e:
            raise HTTPException(
            status_code=500,
            detail=f"Failed to rename conversation: {str(e)}"
        )
        
        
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
        
   
    

        
    
    
        
    

