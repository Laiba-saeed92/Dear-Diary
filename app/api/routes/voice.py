from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from typing import Optional
from app.services.voice_service import voice_service
from app.api.deps import get_current_active_user
from app.models.user import User

router = APIRouter()

@router.post("/upload")
async def upload_voice(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user)
):
    """Upload and transcribe voice diary entry"""
    try:
        result = await voice_service.process_voice_entry(file, current_user.id)
        return {
            "message": "Voice processed successfully",
            "transcription": result["transcription"],
            "file_path": result["file_path"]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    