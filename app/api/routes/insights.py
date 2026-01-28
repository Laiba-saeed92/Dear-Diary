from fastapi import APIRouter, Depends, Query
from app.services.insights_service import InsightsService
from app.api.deps import get_current_active_user
from app.models.user import User
from app.services.entry_service import diary_service

router = APIRouter(prefix="/insights", tags=["Insights"])


def get_entries(user: User):
    result = diary_service.get_user_entries(user["id"])
    return result["data"]


@router.get("/overview")
async def get_overview(
    user: User = Depends(get_current_active_user)
):
    entries = get_entries(user)
    return InsightsService.overview(entries)


@router.get("/mood-distribution")
async def get_mood_distribution(
    page: int = Query(1, ge=1),
    page_size: int = Query(4, le=10),
    user: User = Depends(get_current_active_user)
):
    entries = get_entries(user)
    return InsightsService.mood_distribution(entries, page, page_size)


@router.get("/mood-trend")
async def get_mood_trend(
    user: User = Depends(get_current_active_user)
):
    entries = get_entries(user)
    return InsightsService.mood_trend(entries)


@router.get("/common-themes")
async def get_common_themes(
    user: User = Depends(get_current_active_user)
):
    entries = get_entries(user)
    return InsightsService.common_themes(entries)


@router.get("/best-writing-time")
async def get_best_writing_time(
    user: User = Depends(get_current_active_user)
):
    entries = get_entries(user)
    return InsightsService.best_writing_time(entries)


@router.get("/ai-summary")
async def get_ai_summary(
    user: User = Depends(get_current_active_user)
):
    entries = get_entries(user)

    # signals for AI
    overview = InsightsService.overview(entries)
    common_themes = InsightsService.common_themes(entries)
    best_time = InsightsService.best_writing_time(entries)

    signals = {
        "dominant_mood": overview.get("dominant_mood"),
        "top_themes": common_themes.get("themes", []),
        "best_time": best_time.get("time_range"),
        "entry_count": len(entries)
    }

    return await InsightsService.build_insights(entries, signals)
