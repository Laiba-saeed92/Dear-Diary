from typing import List, Optional
from fastapi import HTTPException
import uuid, asyncio
from app.core.config  import settings
from app.db.database import conversation_collection, chat_collection
from app.db.json_storage import json_storage
from app.models.conversation import ChatResponse, ConversationResponse
from datetime import datetime
from app.utils.serialize import serialize_doc
from bson import ObjectId


class ConversationService:

    @staticmethod
    async def create(user_id: str, title: str) -> str:
        title = title[:50]
        
        convo_doc = {
            
            "user_id": user_id,
            # "id": str(len(data.get("conversations", [])) + 1),
            # "conversation_id": conversation_id,
            "title": title,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "is_deleted": False
        }

        if settings.USE_MONGODB:
            result = await asyncio.to_thread(conversation_collection.insert_one, convo_doc)
            conversation_id = str(result.inserted_id)
        else:
            data = json_storage._load_data()
            conversations = data.get("conversations", [])
            conversations.append(convo_doc)
            data["conversations"] = conversations
            json_storage._save_data(data)

        #return convo_doc["conversation_id"]
        print("Returning chat with conversation_id:", conversation_id)
        return conversation_id 

    @staticmethod
    async def get_all(user_id: str) -> List[dict]:
        if settings.USE_MONGODB:
            docs = await asyncio.to_thread(lambda: list(conversation_collection.find({"user_id": user_id, "is_deleted": False})))
            return [serialize_doc(d) for d in docs]
        else:
            data = json_storage._load_data()
            return [c for c in data.get("conversations", []) if c["user_id"] == user_id and not c.get("is_deleted")]
        
        
        
        

    @staticmethod
    async def get_by_id(conversation_id: str, user_id: str) -> ConversationResponse:
        if settings.USE_MONGODB:
            try:
                obj_id = ObjectId(conversation_id)
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid conversation ID")
              
             
             
             
            conversation_doc = await asyncio.to_thread(
            conversation_collection.find_one,
            {"_id": obj_id, "user_id": user_id, "is_deleted": False}
        )
            if not conversation_doc:
                raise HTTPException(status_code=404, detail="Conversation not found")

        #  Fetch all chats for this conversation
            chat_docs = (await asyncio.to_thread(
                lambda: list(chat_collection.find({"conversation_id": conversation_id}).sort("created_at", 1))
        ))
        else:
            data = json_storage._load_data() or {}
            conversations = data.get("conversations", [])
            conversation_doc = next((c for c in conversations if c["conversation_id"] == conversation_id), None)
            if not conversation_doc:
                raise HTTPException(status_code=404, detail="Conversation not found")
            chat_docs = [c for c in data.get("chats", []) if c["conversation_id"] == conversation_id]
        if "_id" in conversation_doc and "conversation_id" not in conversation_doc:
            conversation_doc["conversation_id"] = str(conversation_doc["_id"])
            conversation_doc.pop("_id", None)
        return ConversationService.to_response(conversation_doc, chat_docs)

            

    #Serialize and return
        #return ConversationService.to_response(conversation_doc, chat_docs)

    @staticmethod
    async def update_title(conversation_id: str, title: str, user_id: str) -> Optional[dict]:
        title = title[:50]
        if settings.USE_MONGODB:
            obj_id = ObjectId(conversation_id)
            result = await asyncio.to_thread(lambda: conversation_collection.find_one_and_update(
                {"_id": obj_id, "user_id": user_id, "is_deleted": False},
                {"$set": {"title": title, "updated_at": datetime.utcnow()}},
                return_document=True
            ))
            return serialize_doc(result) if result else None
        else:
            data = json_storage._load_data()
            for c in data.get("conversations", []):
                if c["conversation_id"] == conversation_id and c["user_id"] == user_id and not c.get("is_deleted"):
                    c["title"] = title
                    c["updated_at"] = datetime.utcnow()
                    json_storage._save_data(data)
                    return c
            return None
    
    
    @staticmethod
    async def delete(conversation_id: str, user_id: str) -> bool:
        if settings.USE_MONGODB:
                obj_id = ObjectId(conversation_id)
                try:
                    result = await asyncio.to_thread(lambda: conversation_collection.update_one(
                 {"_id": obj_id, "user_id": user_id},
                    {"$set": {"is_deleted": True}}
            ))
                except Exception:
            # This happens if conversation_id is not a valid ObjectId
                    return False
                return result.modified_count > 0
        else:
        # JSON storage branch
            data = json_storage._load_data()
            for c in data.get("conversations", []):
                if c["conversation_id"] == conversation_id and c["user_id"] == user_id and not c.get("is_deleted"):
                    c["is_deleted"] = True
                    json_storage._save_data(data)
                    return True
            return False

   
    @staticmethod
    def to_response(conversation_doc: dict, chat_docs: list[dict] = None) -> ConversationResponse:
        """
        Serialize a conversation along with its chats.
        """
        conversation_id = str(conversation_doc.get("_id")) if "_id" in conversation_doc else conversation_doc.get("id")
        #if "conversation_id" not in conversation_doc:
            #raise ValueError("Conversation missing conversation_id")

        chat_responses = []
        if chat_docs:
            for chat in chat_docs:
                chat_responses.append(
                    ChatResponse(
                        id=str(chat["_id"]),
                        conversation_id=chat["conversation_id"],
                        content=chat["content"],
                        chat_by_user=(chat.get("role") == "user"),
                        created_at=chat["created_at"]
                    )
                )

        return ConversationResponse(
            #conversation_id=conversation_doc["conversation_id"],
            id=conversation_id or "",
            title=conversation_doc.get("title", "Untitled"),
            created_at=conversation_doc["created_at"],
            chats=chat_responses
        )
