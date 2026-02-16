# app/services/notification_service.py

from datetime import datetime, date
from app.api.routes import notifications
from app.db.database import user_collection, notification_collection
from app.services.entry_service import diary_service
from app.utils.gemini import GeminiService
from app.models.notification import NotificationDB
from app.services.insights_service  import parse_datetime
from datetime import datetime, date
from app.services.firebase_service import send_multicast_notification



class NotificationService:

    @staticmethod
    async def generate_notifications_for_all_users() -> int:
        """
        Generate AI notifications for users who haven't written today.
        Returns the number of notifications created.
        """
        today = date.today()
        users = user_collection.find({"is_active": True})
        created_count = 0

        for user in users:
            user_id = str(user["_id"])

            # Get last 50 entries
            result = diary_service.get_user_entries_raw(user_id, limit=50)
            entries = result  #.get("data", [])

            # Skip users who wrote today
            for e in entries:
                dt = parse_datetime(e.get("created_at"))
                '''if dt:
                     print(
                    "ENTRY UTC:", dt,
                    "ENTRY DATE:", dt.date(),
                    "TODAY:", today
            )
                continue   ''' 

            last_entry_date = max(
            (
            parse_datetime(e.get("created_at")).date()
            for e in entries
            if parse_datetime(e.get("created_at"))
            ),
            default=None
            )
            total_entries = len(entries)
            streak = 0
            days_since_last_entry = (today - last_entry_date).days if last_entry_date else 999

            # AI prompt
            prompt = f"""
You are a kind, emotionally intelligent journaling assistant.

Your task is to generate gentle, supportive notifications for a journaling app.

IMPORTANT:
- Generate a RANDOM number of notifications between 1 and 4 (inclusive)
- Each notification should feel DIFFERENT in tone, phrasing, and focus
- Avoid repeating ideas, sentence structures, or wording across notifications
- Do NOT mention streak numbers directly unless it feels natural
- Notifications should feel human, warm, and slightly varied each time

Context:
- Total entries: {total_entries}
- Days since last entry: {days_since_last_entry}
- Current streak: {streak}

Rules:
- You MUST return at least one notification
- Return JSON ONLY
[
  {{
    "title": "...",
    "message": "...",
    "type": "missing_entry | streak | reflection | encouragement"
  }}
]
"""
            try:
                notifications = await GeminiService.generate_json(prompt)
            except Exception:
                continue

            # Insert into DB
            import json
            # Ensure notifications is a list
            if isinstance(notifications, dict):
                notifications = [notifications]
            elif isinstance(notifications, str):
                try:
                    notifications = json.loads(notifications)
                    if isinstance(notifications, dict):
                        notifications = [notifications]
                except json.JSONDecodeError:
                    notifications = []
           

            parsed_notifications = []
            for n in notifications:
                if isinstance(n, str):
                    try:
                        n = json.loads(n)
                    except json.JSONDecodeError:
                        continue
                parsed_notifications.append(n)
            docs = [
             {
                "user_id": user_id,
                "title": n.get("title", ""),
                "message": n.get("message", ""),
                "type": n.get("type", "encouragement"),
                "is_read": False,
                "created_at": datetime.utcnow()
            }
            for n in parsed_notifications
            ]

            if docs:
                notification_collection.insert_many(docs)
                created_count += len(docs)
            print(f"User {user_id}: total_entries={total_entries}, days_since_last_entry={days_since_last_entry}")
            print(f"Generated notifications: {notifications}")
            print(f"Parsed notifications: {parsed_notifications}")


        return created_count

    @staticmethod   
    def get_user_notifications(user_id: str, limit: int = 4):
        """
        Fetch the latest notifications for a user.
        Returns a list of NotificationDB models.
        """
        notifications = notification_collection.find(
            {"user_id": user_id}
        ).sort("created_at", -1).limit(limit)

        return [
            NotificationDB(
                id=str(n["_id"]),
                user_id=str(n["user_id"]),
                title=n["title"],
                message=n["message"],
                type=n["type"],
                is_read=n["is_read"],
                created_at=n["created_at"]
            )
            for n in notifications
        ]
        
        # NEW METHOD (Firebase daily mood push)
    @staticmethod
    async def send_daily_mood_notifications():
        users = user_collection.find({"is_active": True, "notification_enabled": True})

        for user in users:
            token = user.get("fcmTokens", [])
            if not token:
                continue

            title = "Your Daily Mood Insight"
            body = "You were mostly happy today! "

            
            fcm_responses =send_multicast_notification(
                    tokens=[token],
                    title=title,
                    body=body
                )
            #it will clean up the dead tokens from DB which are no longer valid and causing errors in sending notifications
            for token, response in fcm_responses.items():
                if response == "NotRegistered":
                    await user_collection.update_one(
                        {"_id": user["_id"]},
                        {"$pull": {"fcmTokens": token}}
                )

            notification_collection.insert_one({
                "user_id": str(user["_id"]),
                "title": title,
                "message": body,
                "type": "reflection",
                "is_read": False,
                "created_at": datetime.utcnow()
            })
        
        
  