from pydantic import BaseModel
from typing import Optional, List
from typing import Generic, List, TypeVar
from pydantic import BaseModel
from pydantic import BaseModel, Field, validator,Field, field_validator


class DiaryEntry(BaseModel):
    id: str 
    user_id: str
    title: Optional[str]
    content: str
    date: str
    timestamp: str
    mood: Optional[str] = None
    emoji: Optional[str] = None 
    voice_file_path: Optional[str] = None #This is the file path (location) of the voice recording for a diary entry.
    ##Optional[str] means it may or may not be provided,If the user hasn’t recorded a voice note, it defaults to None
    has_voice: bool = False #A boolean flag indicating whether the diary entry has a voice recording,False by default → no voice note is attached.If a user uploads a voice note, this can be set to True
    transcription: Optional[str] = None #This is the text version of the voice recording (the transcription).If the voice hasn’t been transcribed yet, it will be None.



class DiaryEntryCreate(BaseModel):
    title: Optional[str]
    content: str= Field(..., description="Diary content cannot be empty")
    mood: Optional[str] = "neutral"
    emoji: Optional[str] = "😐" 
    
    @field_validator("content")
    def content_length(cls, v, info):
        stripped = v.strip()
        if not stripped:
            raise ValueError("Content cannot be empty or just spaces")
        if len(stripped) < 30:
            raise ValueError("Entry is too short. Please write at least 30 characters")
        return stripped
    
    

class DiaryEntryUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    mood: Optional[str] = None
    emoji: Optional[str] = None 
    

#If you didn’t use Optional and kept them as just str, FastAPI would require the user to provide all three fields every time they update, which doesn’t make sense for updates.
    

class DiaryEntryResponse(BaseModel):
    id: str
    user_id: str
    title: Optional[str]
    content: str
    created_at: str
    updated_at: str
    mood: Optional[str] = None
    emoji: Optional[str] = None 
    voice_file_path: Optional[str] = None
    transcription: Optional[str] = None
    has_voice: bool = False
    


T = TypeVar("T")

class PaginatedResponse(BaseModel, Generic[T]):
    page: int
    limit: int
    total: int
    totalPages: int
    data: List[T]

    