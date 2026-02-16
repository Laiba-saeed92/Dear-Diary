from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from typing import List
from app.api.deps import get_current_active_user
from app.models.user import User
import os
from google import genai
from google.genai import types
from app.core.config import settings


router = APIRouter()
client = genai.Client(api_key=settings.GEMINI_API_KEY)


# Setting Limits
MAX_DURATION_SECONDS = 300        # 5 minutes voice
MAX_FILE_SIZE = 7 * 1024 * 1024   # ~7 MB ≈ 5 min audio
MAX_TRANSCRIPTION_CHARS = 5000    # Text limit for both text and voice


@router.post("/voice/transcribe")
async def transcribe_voice(audio: UploadFile = File(...)):
    audio_bytes = await audio.read()
    
     #File size check (~5 min)
    if len(audio_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"Voice recording exceeds {MAX_DURATION_SECONDS // 60} minutes limit."
        )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            "Transcribe this audio clip into clean text.",
            types.Part.from_bytes(
                data=audio_bytes,
                mime_type=audio.content_type,  
            )
        ]
    )
    transcription_text = response.text.strip()

    # Ensure transcription exists
    if not transcription_text:
        raise HTTPException(
            status_code=400,
            detail="Transcription failed or returned empty text."
        )

    #Cap transcription length (5000 chars)
    if len(transcription_text) > MAX_TRANSCRIPTION_CHARS:
        transcription_text = transcription_text[:MAX_TRANSCRIPTION_CHARS]

    return {
        "text": transcription_text,
        "length": len(transcription_text)
        }







