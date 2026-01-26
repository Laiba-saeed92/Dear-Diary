from fastapi import APIRouter, Depends
from typing import Optional, List
from datetime import datetime
#import uuid
from app.models.conversation import ChatCreateRequest, ChatResponse
from app.services.chat_service import ChatService
from app.api.deps import get_current_user
from fastapi import HTTPException

router = APIRouter()

@router.post("/new", response_model=List[ChatResponse])
async def new_chat(data: ChatCreateRequest, user=Depends(get_current_user)):
    """
    Create a new conversation and save the first chat message.
    """
    # If conversation_id is not provided so this is a new chat
    

    # it will save message and create conversation if needed
    chat_response = await ChatService.create_chat(
        user_id=user["id"],
        message=data.content,
        conversation_id=data.conversation_id
    )

    # will return chat + conversation_id
    return chat_response


@router.post("/existing", response_model=List[ChatResponse])
async def existing_chat(data: ChatCreateRequest, user=Depends(get_current_user)):
    """
    Add a new message to an existing conversation.

    """
    from bson import ObjectId
    try:
        ObjectId(data.conversation_id)
    except Exception:
        raise HTTPException(
        status_code=400,
        detail="Invalid conversation_id"
    )

    chat_response = await ChatService.create_chat(
        user_id=user["id"],
        message=data.content,
        conversation_id=data.conversation_id
    )

    return chat_response
