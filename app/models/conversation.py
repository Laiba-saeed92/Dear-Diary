# app/models/conversation.py
#Conversation model
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List ,Dict

class ChatResponse(BaseModel):
    id: str
    content: str
    chat_by: bool
    created_at: datetime
    
class ConversationResponse(BaseModel):
    conversation_id: str
    title: str
    created_at: datetime
    chats: Optional[List["ChatResponse"]] = []

class CreateConversationResponse(BaseModel):
    conversation_id: str

class RenameConversationRequest(BaseModel): #To rename the title if we want
    title: str

class NewChatRequest(BaseModel):
    content: str
    
#Chat models

class ChatCreateRequest(BaseModel):
    conversation_id: str
    content: str


    