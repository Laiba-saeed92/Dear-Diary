# app/services/notification_service.py

from datetime import datetime, date
from app.db.database import user_collection, notification_collection
from app.services.entry_service import diary_service
from app.utils.gemini import GeminiService
from app.models.notification import NotificationDB
from app.services.insights_service import parse_datetime
from app.services.firebase_service import send_multicast_notification


class NotificationService:

    @staticmethod
    async def send_ai_notifications_for_all_users() -> int:
        """
        Generate AI notifications for all active users based on their journal history
        and send via FCM, then store in the database.
        Returns the number of notifications created.
        """
        today = date.today()
        users = user_collection.find({"is_active": True, "notification_enabled": True})
        created_count = 0

        for user in users:
            user_id = str(user["_id"])
            tokens = user.get("fcmTokens", [])
            if not tokens:
                continue  # skip users with no FCM tokens

            # Fetch last 50 entries
            entries = diary_service.get_user_entries_raw(user_id, limit=50)

            # Last entry date
            dates = [parse_datetime(e.get("created_at")).date() for e in entries if parse_datetime(e.get("created_at"))]
            last_entry_date = max(dates, default=None)

            # Total entries and current streak
            total_entries = len(entries)
            streak = user.get("current_streak", 0)
            days_since_last_entry = (today - last_entry_date).days if last_entry_date else 999

            # Build AI prompt
            prompt = f"""
You are a personal diary assistant that remembers the user's habits, preferences, and past entries.

User Context:
- Total entries: {total_entries}
- Last entry date: {last_entry_date}
- Current streak: {streak}

Instruction:
- Generate exactly 1 warm, supportive notification for this user.
- If the user has not written today, encourage them to open the app.
- If the user is active, give a positive notification based on their past data.
- Return JSON ONLY in this format:

{{
  "title": "...",
  "message": "...",
  "type": "encouragement | reflection | missing_entry"
}}
"""
            # Call AI
            try:
                notification = await GeminiService.generate_json(prompt)
            except Exception as e:
                print(f"AI generation failed for user {user_id}: {e}")
                continue

            # Ensure dict
            if isinstance(notification, str):
                import json
                try:
                    notification = json.loads(notification)
                except Exception:
                    continue
            elif isinstance(notification, list):
                notification = notification[0]  # take first if list returned

            title = notification.get("title", "Your Daily Insight")
            message = notification.get("message", "")
            ntype = notification.get("type", "encouragement")

            # Send FCM
            fcm_responses = send_multicast_notification(tokens=tokens, title=title, body=message)

            # Clean up invalid tokens
            for token, response in fcm_responses.items():
                if response == "NotRegistered":
                    user_collection.update_one(
                        {"_id": user["_id"]},
                        {"$pull": {"fcmTokens": token}}
                    )

            # Insert notification into DB
            notification_collection.insert_one({
                "user_id": user_id,
                "title": title,
                "message": message,
                "type": ntype,
                "is_read": False,
                "created_at": datetime.utcnow()
            })

            created_count += 1
            print(f"Notification sent and saved for user {user_id}: {title}")

        return created_count

    @staticmethod
    def get_user_notifications(user_id: str, limit: int = 4):
        """
        Fetch the latest notifications for a user.
        Returns a list of NotificationDB models.
        """
        notifications = notification_collection.find(
            {"user_id": user_id}
        ).sort("_id", -1).limit(limit)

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
