from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.api_v1 import api_router

app = FastAPI(       #when you open http://127.0.0.1:8000/docs Shows app name and details in Swagger UI,Helps developers understand what this API is

    title="Dear Diary API",
    description="A diary application with AI assistant and voice capabilities",
    version="1.0.0"
)

app.add_middleware( #so this part is about who is allowed to talk to your backend,this lets your frontend freely communicate with backend.
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS, #This code gives your app a name and allows your frontend to safely talk to your backend without being blocked by the browser
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1") #it will include all routes defined in api_v1.py file in api

@app.get("/") #it Confirms API is running it helps developers quickly verify the backend is alive
async def root():
    return {"message": "Dear Diary API", "version": "1.0.0"}

@app.get("/health")  #it is used to check if your server is healthy and responsive.
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":  #when you run uvicorn app.main:app --reload the Backend starts,All routers load (auth, users, entries, insights)
    import uvicorn          #and API becomes accessible
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
    

from apscheduler.schedulers.background import BackgroundScheduler
import asyncio
from app.services.notification_service import NotificationService

scheduler = BackgroundScheduler()

async def daily_notification_job():
    # Now this method handles AI generation, FCM sending, and DB insertion
    await NotificationService.send_ai_notifications_for_all_users()

# Helper to run async coroutines in APScheduler
def run_async(coro):
    asyncio.get_event_loop().create_task(coro())

# Schedule the job at 2:00 AM every day
scheduler.add_job(lambda: run_async(daily_notification_job), "cron", hour=2, minute=0)

scheduler.start()

# Shutdown scheduler when app stops
@app.on_event("shutdown")
def shutdown_event():
    scheduler.shutdown()
