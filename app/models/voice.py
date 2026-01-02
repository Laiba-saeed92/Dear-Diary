from pydantic import BaseModel
from datetime import datetime

class VoiceEntry(BaseModel):
    id: str
    user_id: str
    transcription: str
    timestamp: datetime
    
    