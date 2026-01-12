# app/models/conversation.py
#Conversation model
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List ,Dict

class ConversationResponse(BaseModel):
    id: str
    title: str
    created_at: datetime

class CreateConversationResponse(BaseModel):
    conversation_id: str

class RenameConversationRequest(BaseModel): #To rename the title if we want
    title: str

#Chat models

class ChatCreateRequest(BaseModel):
    conversation_id: str
    content: str

class ChatResponse(BaseModel):
    id: str
    content: str
    chat_by: bool
    created_at: datetime
    