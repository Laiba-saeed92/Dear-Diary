# app/routers/chat.py
from fastapi import APIRouter
from app.models.conversation import ChatCreateRequest, ChatResponse
from app.services.chat_service import ChatService
from app.services.conversation_service import ConversationService


router = APIRouter()
@router.post("/user")

async def user_message(data: ChatCreateRequest):
    """
    1. Check if this is the FIRST message
    2. If yes → update conversation title (truncate query)
    3. Save user message
    """

    message_count = ChatService.count_messages(
        data.conversation_id
    )

    if message_count == 0:
        ConversationService._generate_title_from_message(
            #conversation_id=data.conversation_id,
            data.content
        )

    ChatService.save_user_message(
        conversation_id=data.conversation_id,
        content=data.content
    )

    return {"message": "User message saved"}
@router.post("/ai")
async def ai_message(data: ChatCreateRequest):
    """
    AI response saving (to be wired later)
    """
    ChatService.save_ai_message(
        conversation_id=data.conversation_id,
        content=data.content
    )
    return {"message": "AI message saved"}


'''@router.get("/{conversation_id}", response_model=list[ChatResponse])
async def get_chat(conversation_id: str):
    return  ChatService.get_messages(conversation_id)'''

