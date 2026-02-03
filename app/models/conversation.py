# app/models/conversation.py
#Conversation model
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List ,Dict
from datetime import datetime
from pydantic import BaseModel, field_validator

class ChatResponse(BaseModel):
    id: str 
    conversation_id: str
    content: str
    chat_by_user: bool
    created_at: datetime
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() + "Z"
        }
    
class ConversationResponse(BaseModel):
    #conversation_id: str
    id: str
    title: str
    created_at: datetime
    chats: Optional[List[ChatResponse]] = []

class CreateConversationResponse(BaseModel):
    #conversation_id: str
    id: str

class RenameConversationRequest(BaseModel): #To rename the title if we want
    title: str

class  ChatCreateRequest(BaseModel):
    content: str
    conversation_id: Optional[str] = None
    
    @field_validator("content")
    @classmethod
    def content_must_not_be_empty(cls, v: str):
        if not v or not v.strip():
            raise ValueError("content  must contain at least 1 character")
        return v.strip()
    
#Chat models




    