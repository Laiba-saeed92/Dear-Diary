from fastapi import APIRouter, Depends, Query
from app.services.insights_service import InsightsService
from app.api.deps import get_current_active_user
from app.models.user import User
from app.services.entry_service import diary_service
from bson import ObjectId
from app.db.database import entry_collection
from datetime import datetime, timedelta
from app.utils.entry import get_user_entries_raw_7_days

router = APIRouter(prefix="/insights", tags=["Insights"])


def get_user_entries_raw(user_id: ObjectId):
    return list(entry_collection.find({
        "user_id": user_id
    }))
    
'''def get_user_entries_raw_7_days(user_id: str):
    seven_days_ago = datetime.utcnow() - timedelta(days=7)

    # Fetch all user entries first
    all_entries = list(entry_collection.find({"user_id": user_id}))

    # Convert string to datetime and filter
    filtered_entries = [
        e for e in all_entries
        if datetime.fromisoformat(e["created_at"].replace("Z", "")) >= seven_days_ago
    ]

    return filtered_entries'''

    

from bson import ObjectId

@router.get("/overview")
async def get_overview(
    user: dict = Depends(get_current_active_user)  # note: dict type
):
    return await InsightsService.overview( user)



@router.get("/mood-distribution")
async def get_mood_distribution(
    user: dict = Depends(get_current_active_user)
):
    return await InsightsService.mood_distribution(user["id"])


@router.get("/mood-trend")
async def get_mood_trend(
    user: dict = Depends(get_current_active_user)
):
    
    return await InsightsService.mood_trend(user)



@router.get("/common-themes")
async def get_common_themes(
    user: dict = Depends(get_current_active_user)
):
    entries = get_user_entries_raw_7_days(user["id"])
    return await InsightsService.common_themes(entries)


@router.get("/best-writing-time")
async def get_best_writing_time(
    user: dict = Depends(get_current_active_user)
):
    entries = get_user_entries_raw_7_days(user["id"])
    return await InsightsService.best_writing_time(entries)


@router.get("/ai-summary")
async def get_ai_summary(
    user: dict = Depends(get_current_active_user)
):
    entries = get_user_entries_raw_7_days(user["id"])

    # signals for AI
    overview = await InsightsService.overview( user)
    common_themes = await InsightsService.common_themes(entries)
    best_time = await InsightsService.best_writing_time(entries)

    signals = {
        "dominant_mood": overview.get("dominant_mood"),
        "top_themes": common_themes.get("themes", []),
        "best_time": best_time.get("time_range"),
        "entry_count": len(entries)
    }

    return await InsightsService.build_insights(entries, signals)
