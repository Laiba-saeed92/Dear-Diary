from datetime import datetime, timedelta #datetime represents a specific date and time. timedelta represents a duration / time difference.
from typing import List, Dict , Optional
from pydantic import BaseModel, Field
  
#My Memories / History is only for the logged-in user so no user_id field is needed
class HistoryEntryResponse(BaseModel):
    id: str #entry id
    content: str
    mood: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
class CreateHistoryRequest(BaseModel):
    action: str
    entry_id: Optional[str] = None

    class Config:
        from_attributes = True
        
