from fastapi import APIRouter, Depends, HTTPException, Body
from typing import List
from app.models.conversation import ConversationResponse, RenameConversationRequest
from app.services.conversation_service import ConversationService
from app.api.deps  import get_current_user

router = APIRouter()


# GET all conversations for current user
@router.get("/", response_model=List[ConversationResponse])
async def get_conversations(user=Depends(get_current_user)):
    user_id = user["id"]
    db_conversations = await ConversationService.get_all(user_id)
    return [ConversationService.to_response(c) for c in db_conversations]


# GET single conversation by ID
@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(conversation_id: str, user=Depends(get_current_user)):
    convo = await ConversationService.get_by_id(conversation_id, user["id"])
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return convo


# UPDATE conversation title
@router.put("/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(conversation_id: str, update_data: RenameConversationRequest, user=Depends(get_current_user)):
    print("title in update_conversation:", update_data.title)
    updated = await ConversationService.update_title(conversation_id, update_data.title, user["id"])
    if not updated:
        raise HTTPException(status_code=404, detail="Conversation not found or not authorized")
    return ConversationService.to_response(updated)


# DELETE conversation
@router.delete("/{conversation_id}", status_code=200)
async def delete_conversation(conversation_id: str, user=Depends(get_current_user)):
    success = await ConversationService.delete(conversation_id, user["id"])
    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found or not authorized")
    return {"message": "Conversation deleted successfully"}
