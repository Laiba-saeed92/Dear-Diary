from pydantic import BaseModel
from typing import List, Optional
from datetime import date


class OverviewResponse(BaseModel):
    total_entries: int
    day_streak: int
    entries_this_month: int


class MoodItem(BaseModel):
    mood: str
    emoji: Optional[str]
    percentage: int


class MoodDistributionResponse(BaseModel):
    items: List[MoodItem]
    page: int
    page_size: int
    total_moods: int


class MoodTrendResponse(BaseModel):
    trend: str
    message: str


class CommonThemesResponse(BaseModel):
    themes: List[str]
    message: str


class BestWritingTimeResponse(BaseModel):
    time_range: str
    message: str


class AISummaryResponse(BaseModel):
    summary: str


class InsightsResponse(BaseModel):
    overview: OverviewResponse
    mood_distribution: MoodDistributionResponse
    mood_trend: MoodTrendResponse
    common_themes: CommonThemesResponse
    best_writing_time: BestWritingTimeResponse
    ai_summary: AISummaryResponse
    
class Overview(BaseModel):
    dominant_mood: str
    top_themes: List[str]
    best_time: str      # e.g "6:00"
    entry_count: int
    
class AiSummary(BaseModel):
    summary: str        # required field


# Full monthly report

class MonthlyReport(BaseModel):
    overview: Overview
    ai_summary: AiSummary
    url: Optional[str] = None
