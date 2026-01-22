from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from typing import List, Optional
from app.services.entry_service import diary_service
from app.models.entry import DiaryEntryCreate, DiaryEntryUpdate, DiaryEntryResponse
from app.api.deps import get_current_active_user, get_current_user
from app.models.user import User
from fastapi import HTTPException
import traceback
#from app.services.voice_service import voice_service
from datetime import datetime



router = APIRouter()

@router.post("/entries", status_code=201)
async def create_entry(
    entry_data: DiaryEntryCreate,
    current_user: User = Depends(get_current_active_user)
):
    """
    Create a new diary entry (text-based)
    """
    try:
        print("Creating entry for user:", current_user["id"])
        entry = await diary_service.create_entry(current_user["id"], entry_data.dict())
        return entry
    except HTTPException:
        raise
    except Exception as e:
        print("Traceback")
        print(traceback.format_exc())  # prints full error to console
        raise HTTPException(status_code=500, detail=str(e))

'''@router.post("/entries/voice", response_model=DiaryEntryResponse, status_code=201)
async def create_entry_with_voice(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    mood: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user)
):
    """
    Create diary entry from voice recording
    Voice file will be transcribed and saved as diary entry
    """

    
    try:
        # Process voice file
        voice_result = voice_service.process_voice_entry(file, current_user.id)
        
        # Prepare entry data
        entry_dict = {
            "title": title or f"Voice Entry - {datetime.now().strftime('%Y-%m-%d')}",
            "content": voice_result["transcription"],
            "mood": mood,
            "voice_file_path": voice_result["file_path"],
            "transcription": voice_result["transcription"],
            "has_voice": True
        }
        
        entry = diary_service.create_entry(current_user.id, entry_dict)
        return entry
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))'''

@router.get("/entries", response_model=List[DiaryEntryResponse])
async def get_entries(
    skip: int = 0,
    limit: int = 100,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    mood: Optional[str] = None,
    emoji: Optional[str] = None,

    current_user: User = Depends(get_current_active_user)
):
    """
    Get all diary entries for current user
    Supports filtering by date range, mood, and tags
    """
    print("my current user",current_user)
    entries = diary_service.get_user_entries(
        current_user["id"],
        skip=skip,
        limit=limit,
        date_from=date_from,
        date_to=date_to,
        mood=mood,
        emoji=emoji,
        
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
    entry =diary_service.get_entry(entry_id)
    if not entry or entry.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=404, detail="Entry not found")
    return entry

'''@router.get("/entries/{entry_id}/modifiable")
async def check_entry_modifiable(
    entry_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Check if an entry can be modified (within 24 hours)
    Returns information about modification status
    """
    entry = diary_service.get_entry(entry_id)
    if not entry or entry.get("user_id") != current_user.id:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    status_info = diary_service.get_entry_modifiable_status(entry_id)
    return status_info'''

'''@router.get("/entries/date/{date}", response_model=DiaryEntryResponse)
async def get_entry_by_date(
    date: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get diary entry for a specific date (YYYY-MM-DD format)
    """
    entry = diary_service.get_entry_by_date(current_user.id, date)
    if not entry:
        raise HTTPException(status_code=404, detail="No entry found for this date")
    return entry'''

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
    
    
    entry = diary_service.get_entry(entry_id)
    print(entry)
    
    if not entry or entry.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    try:
        updated = diary_service.update_entry(entry_id, entry_data.dict(exclude_unset=True))
        print("c", update_entry)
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
    entry = diary_service.get_entry(entry_id)
    print("hehehehheh:", entry)
    if not entry or entry.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    try:
        success = diary_service.delete_entry(entry_id, current_user["id"])
        if not success:
            raise HTTPException(status_code=400, detail="Failed to delete entry")
        print("ENTRY NOT FOUND, RETURNING FALSE")
        return 
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

'''@router.get("/entries/stats/count")
async def get_entry_count(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get total count of diary entries for current user
    """
    count = diary_service.get_entry_count(current_user.id)
    return {"total_entries": count}'''
