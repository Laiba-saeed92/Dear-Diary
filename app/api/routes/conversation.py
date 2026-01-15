# app/routers/conversation.py
from fastapi import APIRouter, Depends
from app.services.conversation_service import ConversationService
from app.models.conversation import (
    ConversationResponse,
    CreateConversationResponse,
    RenameConversationRequest, NewChatRequest
)
from app.api.deps import get_current_user, get_current_active_user

router = APIRouter()


@router.post("/new", response_model=CreateConversationResponse)
async def new_chat(
    payload: NewChatRequest,
    current_user=Depends(get_current_active_user)
):
    """
    this is alled when user clicks new chat
    """
    conversation_id = ConversationService.create(
        user_id=current_user["id"], first_message=payload.content
    )
    return {"conversation_id": conversation_id}



@router.get("/", response_model=list[ConversationResponse])
async def get_conversations(
    current_user=Depends(get_current_active_user)
):
    return ConversationService.get_all(current_user["id"])



@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(conversation_id: str, current_user=Depends(get_current_user)):
    conversation_data = ConversationService.get_one(conversation_id, current_user["id"])
    return conversation_data




@router.patch("/{conversation_id}") # conversation_id is a dynamic value coming from the URL, Used to identify which conversation to update
def rename_conversation(
    conversation_id: str,
    data: RenameConversationRequest,
    current_user=Depends(get_current_user)
):
    ConversationService.rename(
        conversation_id,
        current_user["id"],
        data.title
    )
    return {"message": "Conversation renamed"}



@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user=Depends(get_current_user)
):
    ConversationService.delete(
        conversation_id,
        current_user["id"]
    )
    return {"message": "Conversation deleted"}
