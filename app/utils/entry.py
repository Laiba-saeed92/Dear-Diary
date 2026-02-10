from app.db.database import entry_collection
from datetime import datetime, timedelta

def get_user_entries_raw_7_days(user_id: str):
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    
    all_entries = list(entry_collection.find({"user_id": user_id}))

    filtered_entries = [
        e for e in all_entries
        if datetime.fromisoformat(e["created_at"].replace("Z", "")) >= seven_days_ago
    ]
    return filtered_entries
