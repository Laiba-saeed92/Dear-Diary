# app/models/conversation.py
#Conversation model
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List ,Dict
from datetime import datetime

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
    
#Chat models




    