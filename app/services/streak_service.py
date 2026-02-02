from datetime import datetime, timedelta

def update_user_streak(user: dict) -> dict:
    """
    Increases streak ONLY on the first entry of the day
    """
    today = datetime.utcnow().date()

    last_entry_date = user.get("last_entry_date")
    last_date = last_entry_date.date() if last_entry_date else None

    #First entry ever
    if last_date is None:
        user["current_streak"] = 1

    # Already wrote today → DO NOTHING
    elif last_date == today:
        return user

    # Consecutive day
    elif last_date == today - timedelta(days=1):
        user["current_streak"] += 1

    #Missed a day → streak breaks
    else:
        user["current_streak"] = 1

    # Update metadata
    user["last_entry_date"] = datetime.utcnow()
    user["longest_streak"] = max(
        user.get("longest_streak", 0),
        user["current_streak"]
    )

    return user
