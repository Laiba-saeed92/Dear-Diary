from fastapi import APIRouter, HTTPException
from app.services.notification_service import NotificationService

router = APIRouter()

@router.post("/test-daily-notifications")
async def test_daily_notifications():
    """
    Temporary route to test if daily mood notifications are popping.
    This will call the existing send_daily_mood_notifications function.
    """
    try:
        await NotificationService.send_ai_notifications_for_all_users()
        return {"message": "Test notifications sent successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send test notifications: {str(e)}")
