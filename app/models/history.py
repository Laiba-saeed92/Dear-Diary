from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class HistoryEntry(BaseModel):
    id: str
    user_id: str
    action: str  # "created", "updated", "deleted", "viewed"
    entry_id: Optional[str] = None
    timestamp: str
    metadata: Optional[dict] = None

class HistoryCreate(BaseModel):
    action: str
    entry_id: Optional[str] = None
    metadata: Optional[dict] = None