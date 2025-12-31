from fastapi import APIRouter, Depends
from app.api.deps import get_current_active_user
from app.models.user import User
from app.services.insights_service import insights_service

router = APIRouter()

@router.get("/mood")
async def get_mood_analytics(current_user: User = Depends(get_current_active_user)):
    """Get mood analytics"""
    return await insights_service.get_mood_analytics(current_user.id)

@router.get("/streak")
async def get_writing_streak(current_user: User = Depends(get_current_active_user)):
    """Get writing streak information"""
    return await insights_service.get_writing_streak(current_user.id)

@router.get("/tags")
async def get_tag_analytics(current_user: User = Depends(get_current_active_user)):
    """Get tag usage analytics"""
    return await insights_service.get_tag_analytics(current_user.id)

@router.get("/time")
async def get_time_analytics(current_user: User = Depends(get_current_active_user)):
    """Get time-based writing analytics"""
    return await insights_service.get_time_analytics(current_user.id)

@router.get("/voice")
async def get_voice_analytics(current_user: User = Depends(get_current_active_user)):
    """Get voice entry analytics"""
    return await insights_service.get_voice_analytics(current_user.id)

@router.get("/all")
async def get_all_insights(current_user: User = Depends(get_current_active_user)):
    """Get all insights combined"""
    return {
        "mood": await insights_service.get_mood_analytics(current_user.id),
        "streak": await insights_service.get_writing_streak(current_user.id),
        "tags": await insights_service.get_tag_analytics(current_user.id),
        "time": await insights_service.get_time_analytics(current_user.id),
        "voice": await insights_service.get_voice_analytics(current_user.id)
    }
    