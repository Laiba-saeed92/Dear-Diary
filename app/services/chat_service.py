# app/services/chat_service.py
from datetime import datetime
from app.db.database import chat_collection

class ChatService:

    @staticmethod
    def save_user_message(conversation_id: str, content: str):
        chat_collection.insert_one({
            "conversation_id": str(conversation_id), #force string
            "content": content,
            "chat_by": True,
            "created_at": datetime.utcnow()
        })

    @staticmethod
    def save_ai_message(conversation_id: str, content: str):
        chat_collection.insert_one({
            "conversation_id": conversation_id,
            "content": content,
            "chat_by": False,
            "created_at": datetime.utcnow()
        })

    '''@staticmethod
    def get_messages(conversation_id: str):
        cursor = chat_collection.find(
            {"conversation_id": conversation_id}
        ).sort("created_at", 1)

        return [
            {
                "conversation_id": str(m["conversation_id"]),
                "content": m["content"],
                "chat_by": m["chat_by"],
                "created_at": m["created_at"]
            }
            for m in cursor
        ]'''

    @staticmethod
    def count_messages(conversation_id: str) -> int:
        return  chat_collection.count_documents({
            "conversation_id": conversation_id
        })
