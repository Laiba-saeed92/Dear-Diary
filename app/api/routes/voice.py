from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from typing import List
from app.api.deps import get_current_active_user
from app.services.voice_service import voice_service
from app.models.user import User
from app.models.voice import VoiceEntry


router= APIRouter()
@router.post("/upload-audio", response_model=VoiceEntry, status_code=status.HTTP_201_CREATED)
async def upload_audio_file(
    audio_file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user)
):
    # Correct property: content_type
    if audio_file.content_type not in ["audio/mpeg", "audio/wav", "audio/x-wav", "audio/mp3"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid audio file format. Supported formats: mp3, wav."
        )
    
    # Read file bytes
    audio_bytes = audio_file.read()
    
    # Transcribe
    text = voice_service.transcribe_voice(audio_bytes)
    
    # Save entry
    entry = voice_service.create_voice_entry(
        user_id=current_user["id"], text=text
    )
    
    return {
        "text": text,
        "entry": entry
    }

@router.get("/get_voice_entries", response_model=List[VoiceEntry])
async def get_voice_entries(
        current_user: User = Depends(get_current_active_user)
    ):
        # Get all voice entries of logged-in user
        entries = voice_service.get_voice_entries_by_user(current_user.id)
        
        
        
    

 