# app/services/notification_service.py

from datetime import datetime, date
from app.db.database import user_collection, notification_collection
from app.services.entry_service import diary_service
from app.utils.gemini import GeminiService
from app.models.notification import NotificationDB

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
            result = await diary_service.get_user_entries(user_id, limit=50)
            entries = result.get("data", [])

            # Skip users who wrote today
            if any(e.get("created_at") and e["created_at"].date() == today for e in entries):
                continue

            last_entry_date = max(
                (e["created_at"].date() for e in entries if e.get("created_at")),
                default=None
            )
            total_entries = len(entries)
            streak = 0
            days_since_last_entry = (today - last_entry_date).days if last_entry_date else 999

            # AI prompt
            prompt = f"""
You are a kind journaling assistant.
Generate 2–3 gentle notifications for a user who hasn't written today.

Context:
- Total entries: {total_entries}
- Days since last entry: {days_since_last_entry}
- Current streak: {streak}

Return JSON ONLY:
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
            docs = [
                {
                    "user_id": user_id,
                    "title": n["title"],
                    "message": n["message"],
                    "type": n["type"],
                    "is_read": False,
                    "created_at": datetime.utcnow()
                }
                for n in notifications
            ]

            if docs:
                notification_collection.insert_many(docs)
                created_count += len(docs)

        return created_count

    @staticmethod
    def get_user_notifications(user_id: str, limit: int = 20):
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
