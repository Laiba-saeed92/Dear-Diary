import uuid
import tempfile
from datetime import datetime
from typing import Dict , Optional, List
# import  whisper 
from app.utils.serialize import serialize_doc , deserialize_doc
from app.core.config import settings
from app.models.voice import VoiceEntry
import openai
import io
from app.core.config import settings
if settings.USE_MONGODB:
    from app.db.database import voice_collection
else:
    from app.db.json_storage import json_storage
    
class VoiceService:
    def __init__(self, gemini_api_key: str):
        self.api_key = gemini_api_key
        openai.api_key = gemini_api_key # Set your Gemini key
        # No local Whisper model needed
        # All transcription happens on Gemini servers

    async def transcribe_voice(self, audio_bytes: bytes) -> str:
        """
        Transcribe audio bytes to text using Gemini API.
        Supports mp3, wav, and other standard audio files. here we have audio files in mp3 format
        """ 
        audio_file = io.BytesIO(audio_bytes)
        audio_file.name = "voice.mp3"  # Some APIs require a filename

        # Call Gemini transcription model
        response = openai.Audio.transcriptions.acreate(
            model="gemini-1a",  # Gemini audio model
            file=audio_file
        )
        return response.text
        
    def create_voice_entry(self, user_id: str, text: str )-> VoiceEntry:
        entry= VoiceEntry(
            id=f"voice_{uuid.uuid4().hex[:8]}",
            user_id=user_id,
            transcription=text,
            timestamp=datetime.utcnow()
        
            
        )
            

        if settings.USE_MONGODB:
            db_entry= deserialize_doc(entry)
            voice_collection.insert_one(db_entry)
            entry= serialize_doc(db_entry)
        else:
            data = json_storage._load_data()
            voices = data.get("voices", [])
            voices.append(entry)
            data["voices"] = voices
            json_storage._save_data(data)

        return VoiceEntry(**entry)
    
    async def get_user_voice_entries(self, user_id: str) -> List[VoiceEntry]:
        
        '''Get all voice entries for a user
        '''
        if settings.USE_MONGODB:
            docs = voice_collection.find({"user_id": user_id})
            return [
                VoiceEntry(
                    id=str(doc["_id"]),
                    user_id=doc["user_id"],
                    transcription=doc["transcription"],
                    timestamp=doc["timestamp"]
                )
                for doc in docs
            ]
        else:
            data = json_storage._load_data()
            return [
                VoiceEntry(**v)
                for v in data.get("voices", [])
                if v["user_id"] == user_id
            ]


voice_service = VoiceService(gemini_api_key=settings.GEMINI_API_KEY)
       
       
        
       