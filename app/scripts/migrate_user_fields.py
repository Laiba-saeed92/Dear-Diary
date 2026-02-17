# scripts/migrate_user_fields.py

import asyncio
from app.db.database import user_collection  # make sure this imports your MongoDB collection

async def migrate_users():
    users = user_collection.find({})
    for user in users:
        # Merge old and new FCM tokens
        tokens = list(set(user.get("fcmTokens", []) + user.get("fcm_tokens", [])))
        
        # Decide on notification_enabled value
        notification_enabled = user.get("notification_enabled", user.get("notifications_enabled", True))
        
        # Update the user document
        user_collection.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "fcmTokens": tokens,
                    "notification_enabled": notification_enabled
                },
                "$unset": {
                    "fcm_tokens": "",
                    "notifications_enabled": ""
                }
            }
        )
    print("Migration complete!")

# Run the script
if __name__ == "__main__":
    asyncio.run(migrate_users())
