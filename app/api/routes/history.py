from fastapi import APIRouter, Depends, HTTPException, status
from app.api.deps import get_current_active_user
from app.models.user import User
from app.services.history_service import history_service

router = APIRouter()

@router.get("/")
async def get_user_history(
    limit: int = 50,
    current_user: User = Depends(get_current_active_user)
):
    """Get user's activity history"""
    history = await history_service.get_user_history(current_user.id, limit)
    return {"history": history}

@router.get("/entry/{entry_id}")
async def get_entry_history(
    entry_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get history for a specific entry"""
    from app.db.json_storage import json_storage
    entry = json_storage.get_entry_by_id(entry_id)
    if not entry or entry.get("user_id") != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry not found")
    
    history = await history_service.get_entry_history(entry_id)
    return {"history": history}
