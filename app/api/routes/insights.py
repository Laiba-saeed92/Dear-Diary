from fastapi import APIRouter, Depends, Query
from app.models.insights import InsightsResponse
from app.services.insights_service import InsightsService
from app.api.deps import get_current_active_user
from app.models.user import User
from app.services.entry_service import diary_service

router = APIRouter()


@router.get("/insights", response_model=InsightsResponse)
async def get_insights(
    page: int = Query(1, ge=1),
    page_size: int = Query(4, le=10),
    user: User = Depends(get_current_active_user)
):
    # Fetch entries
    entries = diary_service.get_user_entries(user["id"])

    # Deterministic insights (NO LLM)
    overview = InsightsService.overview(entries)
    mood_distribution = InsightsService.mood_distribution(entries, page, page_size)
    mood_trend = InsightsService.mood_trend(entries)
    common_themes = InsightsService.common_themes(entries)
    best_time = InsightsService.best_writing_time(entries)

    # Signals for AI (important)
    signals = {
        "dominant_mood": overview.get("dominant_mood"),
        "top_themes": common_themes.get("themes", []),
        "best_time": best_time.get("best_time"),
        "entry_count": len(entries)
    }

    # AI summary (LLM-based, async)
    ai_summary = await InsightsService.build_insights(entries, signals)

    return {
        "overview": overview,
        "mood_distribution": mood_distribution,
        "mood_trend": mood_trend,
        "common_themes": common_themes,
        "best_writing_time": best_time,
        "ai_summary": ai_summary
    }
