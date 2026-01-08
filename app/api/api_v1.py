from fastapi import APIRouter
from app.api.routes import auth, entry, user #insights, #assistant_ai, history #,voice

api_router = APIRouter() #object of apirouter class
# User profile routes so no prefix needed already in router
api_router.include_router(user.router,prefix="/users", tags=["Users"])
api_router.include_router(auth.router,  prefix="/Auth", tags=["Auth"])
api_router.include_router(entry.router, prefix="/diary", tags=["diary"])
#api_router.include_router(insights.router, prefix="/insights", tags=["insights"])
#api_router.include_router(assistant_ai.router, prefix="/assistant", tags=["assistant"])
#api_router.include_router(history.router, prefix="/my-memorieshistory", tags=["My Memories"])
#api_router.include_router(voice.router, prefix="/voice", tags=["voice"])
