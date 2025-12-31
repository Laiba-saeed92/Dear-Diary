from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from typing import List, Optional
from app.services.diary_service import diary_service
from app.models.diary import DiaryEntryCreate, DiaryEntryUpdate, DiaryEntryResponse
from app.api.deps import get_current_active_user
from app.models.user import User

router = APIRouter(prefix="/diary", tags=["Diary"])

@router.post("/entries", response_model=DiaryEntryResponse, status_code=201)
async def create_entry(
    entry_data: DiaryEntryCreate,
    current_user: User = Depends(get_current_active_user)
):
    """
    Create a new diary entry (text-based)
    """
    entry = await diary_service.create_entry(current_user.id, entry_data.dict())
    return entry

@router.post("/entries/voice", response_model=DiaryEntryResponse, status_code=201)
async def create_entry_with_voice(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    mood: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user)
):
    """
    Create diary entry from voice recording
    Voice file will be transcribed and saved as diary entry
    """
    from app.services.voice_service import voice_service
    from datetime import datetime
    
    try:
        # Process voice file
        voice_result = await voice_service.process_voice_entry(file, current_user.id)
        
        # Prepare entry data
        entry_dict = {
            "title": title or f"Voice Entry - {datetime.now().strftime('%Y-%m-%d')}",
            "content": voice_result["transcription"],
            "mood": mood,
            "tags": tags.split(",") if tags else [],
            "voice_file_path": voice_result["file_path"],
            "transcription": voice_result["transcription"],
            "has_voice": True
        }
        
        entry = await diary_service.create_entry(current_user.id, entry_dict)
        return entry
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/entries", response_model=List[DiaryEntryResponse])
async def get_entries(
    skip: int = 0,
    limit: int = 100,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    mood: Optional[str] = None,
    tags: Optional[str] = None,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get all diary entries for current user
    Supports filtering by date range, mood, and tags
    """
    tags_list = tags.split(",") if tags else None
    
    entries = await diary_service.get_user_entries(
        current_user.id,
        skip=skip,
        limit=limit,
        date_from=date_from,
        date_to=date_to,
        mood=mood,
        tags=tags_list
    )
    return entries

@router.get("/entries/{entry_id}", response_model=DiaryEntryResponse)
async def get_entry(
    entry_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get a specific diary entry by ID
    """
    entry = await diary_service.get_entry(entry_id)
    if not entry or entry.get("user_id") != current_user.id:
        raise HTTPException(status_code=404, detail="Entry not found")
    return entry

@router.get("/entries/{entry_id}/modifiable")
async def check_entry_modifiable(
    entry_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Check if an entry can be modified (within 24 hours)
    Returns information about modification status
    """
    entry = await diary_service.get_entry(entry_id)
    if not entry or entry.get("user_id") != current_user.id:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    status_info = await diary_service.get_entry_modifiable_status(entry_id)
    return status_info

@router.get("/entries/date/{date}", response_model=DiaryEntryResponse)
async def get_entry_by_date(
    date: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get diary entry for a specific date (YYYY-MM-DD format)
    """
    entry = await diary_service.get_entry_by_date(current_user.id, date)
    if not entry:
        raise HTTPException(status_code=404, detail="No entry found for this date")
    return entry

@router.put("/entries/{entry_id}", response_model=DiaryEntryResponse)
async def update_entry(
    entry_id: str,
    entry_data: DiaryEntryUpdate,
    current_user: User = Depends(get_current_active_user)
):
    """
    Update a diary entry
    Only entries created within the last 24 hours can be updated
    Only provided fields will be updated
    """
    entry = await diary_service.get_entry(entry_id)
    if not entry or entry.get("user_id") != current_user.id:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    try:
        updated = await diary_service.update_entry(entry_id, entry_data.dict(exclude_unset=True))
        if not updated:
            raise HTTPException(status_code=400, detail="Failed to update entry")
        return updated
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))

@router.delete("/entries/{entry_id}", status_code=204)
async def delete_entry(
    entry_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete a diary entry
    Only entries created within the last 24 hours can be deleted
    """
    entry = await diary_service.get_entry(entry_id)
    if not entry or entry.get("user_id") != current_user.id:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    try:
        success = await diary_service.delete_entry(entry_id)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to delete entry")
        return None
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))

@router.get("/entries/stats/count")
async def get_entry_count(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get total count of diary entries for current user
    """
    count = await diary_service.get_entry_count(current_user.id)
    return {"total_entries": count}
