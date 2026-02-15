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


MAX_DURATION_SECONDS = 300      # 5 minutes
MAX_TRANSCRIPTION_CHARS = 6000  # Match text entry limit


@router.post("/voice/transcribe")
async def transcribe_voice(audio: UploadFile = File(...)):
    audio_bytes = await audio.read()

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

    return {
        "text": response.text
    }







