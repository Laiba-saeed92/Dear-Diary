# app/api/routes/notifications.py

from fastapi import APIRouter, Depends
from typing import List
from app.models.user import User
from app.api.deps import get_current_active_user
from app.services.notification_service import NotificationService
from app.models.notification import NotificationDB

router = APIRouter()


@router.get("/", response_model=List[NotificationDB])
async def get_notifications(user: User = Depends(get_current_active_user)):
    """
    Fetch the latest notifications for the logged-in user.
    """
    return NotificationService.get_user_notifications(user["id"])


@router.post("/generate")
async def generate_notifications():
    """
    Generate AI notifications for all users who haven't written today.
    """
    created_count = await NotificationService.generate_notifications_for_all_users()
    return {"notifications_created": created_count}

@router.post("/send-daily-mood")
async def send_daily_mood():
    await NotificationService.send_daily_mood_notifications()
    return {"status": "Daily mood notifications sent"}
