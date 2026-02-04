# app/models/notification.py

from pydantic import BaseModel
from datetime import datetime
from typing import Literal, Optional

class NotificationBase(BaseModel):
    title: Optional[str]
    message: str
    type: Literal["missing_entry", "streak", "reflection", "encouragement"]

class NotificationCreate(NotificationBase):
    user_id: str

class NotificationDB(NotificationBase):
    id: str
    user_id: str
    title: Optional[str]
    message: str
    type: Literal["missing_entry", "streak", "reflection", "encouragement"]
    is_read: bool= False
    created_at: datetime

    class Config:
        orm_mode = True
        
