from fastapi import APIRouter
from app.api.routes import auth, entry, user, conversation, chat , voice,insights , notifications , test_notifications,auth_router

api_router = APIRouter() #object of apirouter class
# User profile routes so no prefix needed already in router
api_router.include_router(user.router,prefix="/users", tags=["Users"])
api_router.include_router(auth.router,  prefix="/auth", tags=["Auth"])
api_router.include_router(entry.router, prefix="/diary", tags=["diary"])
api_router.include_router(conversation.router, prefix="/conversation", tags=["conversation"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(insights.router, prefix="/insights", tags=["insights"])
api_router.include_router(notifications.router, prefix="/notification", tags=["notification"])
api_router.include_router(voice.router, prefix="/voice", tags=["voice"])
api_router.include_router(test_notifications.router, prefix="/test_notifications", tags=["test_notifications"])
api_router.include_router(auth_router.router, prefix="/Auth", tags=["Authentication"])

