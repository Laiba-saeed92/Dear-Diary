from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import List
import re
from collections import Counter
from unittest import result
#from app.api.routes import user
from app.utils.entry import get_user_entries_raw_7_days
from app.services.insights_ai_service import InsightsAIService
from datetime import datetime
from app.models.insights import Overview, AiSummary, MonthlyReport
from app.services.entry_service import DiaryService
from bson import ObjectId
from app.db.database import entry_collection
from app.utils.gemini import GeminiService
from datetime import timezone
from zoneinfo import ZoneInfo

def parse_datetime(value):
        """
        Safely parse ISO datetime with or without Z
        """
        if isinstance(value, datetime):
         return value

        if isinstance(value, str):
         return datetime.fromisoformat(value.replace("Z", "+00:00"))

        return None



class InsightsService:

    @staticmethod
    async def overview(user: dict):

        
        total_entries = DiaryService.get_total_entries(user["id"])
        entries_this_month = DiaryService.get_total_entries_this_month(user["id"])
        return {
            "total_entries": total_entries,
            "entries_this_month": entries_this_month,
            "day_streak": user.get("current_streak", 0),
           "longest_streak": user.get("longest_streak", 0)
        }
        
        



    @staticmethod
    async def mood_distribution(user_id: str):
        pipeline = [
    # Count each mood + emoji
        {"$match": {"user_id": user_id}},
        {
        "$group": {
            "_id": {"mood": "$mood", "emoji": "$emoji"},
            "count": {"$sum": 1}
        }
        },
    # Sort so top emoji comes first
        {"$sort": {"count": -1}},
    # Group again by mood, pick first emoji (highest count)
        {
        "$group": {
            "_id": "$_id.mood",
            "topEmoji": {"$first": "$_id.emoji"},
            "moodCount": {"$sum": "$count"}
        }
        }
        ]
        result = list(entry_collection.aggregate(pipeline))

#total = sum(r["moodCount"] for r in result) or 1
#items = [
#  {
#        "mood": r["_id"],
#        "emoji": r["topEmoji"],
#        "percentage": round((r["moodCount"] / total) * 100)
#    }
#    for r in result
#]
#return items

# Sort moods by count descending (just in case)
        result.sort(key=lambda x: x["moodCount"], reverse=True)

# Total count
        total = sum(r["moodCount"] for r in result) or 1

# Convert to percentage items
        items = [
         {
        "mood": r["_id"],
        "emoji": r["topEmoji"],
        "count": r["moodCount"],
        "percentage": round((r["moodCount"] / total) * 100)
        }
        for r in result
        ]

# Take top 5
        top_items = items[:3]

# Combine rest as "others"
        others = items[3:]

        if others:
            others_count = sum(o["count"] for o in others)
            others_percentage = round((others_count / total) * 100)

            top_items.append({
                "mood": "others",
                "emoji": "👀",
                "count": others_count,
                "percentage": others_percentage
        })

        return {"items": top_items}


        
        
    
        
    
    @staticmethod
    async def mood_trend(user: dict):
    
        mood_scores = {
        "Happy": 3,
        "Excited": 4,       # positive mood
        "Calm": 2,
        "Neutral": 1,
        "Bored": -1,        # negative mood
        "Stressed": -2,
        "Sad": -3,
        "Anxious": -2       # negative mood
        }
         # Fetch entries for the last 7 days
        entries = get_user_entries_raw_7_days(user["id"])
        
        if not entries:
            return {
                "message": "You haven't added any entries this week.",
                "trend": "No Data"
            }

    # Debug: check what entries are returned
        print("Number of entries:", len(entries))
        for e in entries:
            print(e["title"], e["created_at"], e["mood"])

        score = sum(mood_scores.get(e.get("mood"), 0) for e in entries)
            # Prepare prompt for Gemini
        prompt = f"""
You are a kind, emotionally intelligent journaling assistant.
Return ONLY valid JSON.
Do not add explanations.just one line message(max 15 words) .Also say improving, declining or stable.
Do not wrap in markdown.

A user has the following mood score over the past week: {score}.
- Positive score means improving mood
- Negative score means declining mood
- Zero score means stable mood

Generate a short, warm, supportive message describing the user's mood trend.
Also return the trend name (Improving / Declining / Stable) in JSON like:

{{"message": "..."}}
"""

        result = await GeminiService.generate_json(prompt)
        return result

    '''if score > 0:
            return {
                "trend": "Improving",
                "message": "Your overall mood has been improving over the past week. Keep it up!"
            }
        elif score < 0:
            return {
                "trend": "Declining",
                "message": "Your mood seems a bit low recently. Be kind to yourself."
            }
        else:
            return {
                "trend": "Stable",
                "message": "Your mood has been stable over the past week."
            }
        '''
            
    @staticmethod
    async def common_themes(entries):
        if not entries:
            return {
                "themes": [],
                "message": "Not enough data to identify common themes yet."
            }

        text = " ".join(e["content"].lower() for e in entries)

        theme_map = {
            "work": ["work", "job", "office", "internship", "project"],
            "stress": ["stress", "pressure", "tired", "overwhelmed", "burnout"],
            "growth": ["growth", "learning", "improve", "progress", "skills"],
            "family": ["family", "mother", "father", "sister", "brother"],
            "relaxation": ["relax", "rest", "sleep", "calm", "peace"],
            "health": ["health", "exercise", "mental", "energy"],
            "goals": ["goal", "future", "dream", "plan", "ambition"]
        }

        counter = Counter()

        for theme, keywords in theme_map.items():
            for word in keywords:
                matches = re.findall(rf"\b{word}\b", text)
                counter[theme] += len(matches)
        top_themes = [k for k, v in counter.most_common(3) if v > 0]

        # Prompt Gemini to generate message
        prompt = f"""
You are a kind, emotionally intelligent journaling assistant.

The user frequently writes about the following themes: {top_themes}.
Generate a warm, friendly, and supportive  message for the user.
Write ONE short, friendly sentence (max 15 words) describing this.
Do NOT include emojis.
Do NOT include titles.
Do NOT explain.
Return ONLY valid JSON exactly like this:
{{"message": "You often write about ..."}}

"""

        result = await GeminiService.generate_json(prompt)
        return result       

        # Remove themes with zero mentions
    '''counter = Counter({k: v for k, v in counter.items() if v > 0})

        if not counter:
            return {
                "themes": [],
                "message": "Your entries are quite diverse, with no dominant recurring theme yet."
            }

        top_themes = counter.most_common(3)
        theme_names = [t[0] for t in top_themes]

        # Dynamic message generation
        if "stress" in theme_names and "work" in theme_names:
            message = "You frequently write about work-related stress and challenges, suggesting a demanding phase in your professional life."
        elif "growth" in theme_names:
            message = "Your writing reflects a strong focus on personal growth and learning."
        elif "family" in theme_names:
            message = "Family appears to be a central part of your thoughts and reflections."
        elif "relaxation" in theme_names:
            message = "You often write about rest and relaxation, indicating a need for comfort and downtime."
        else:
            message = f"You frequently write about {', '.join(theme_names)}."

        return {
           # "themes": theme_names,
            "message": message
    }'''
    
    @staticmethod
    def get_time_bucket(hour: int):
        if 5 <= hour < 12:
            return "morning", "around 6–10 AM"
        elif 12 <= hour < 17:
            return "afternoon", "around 1–4 PM"
        elif 17 <= hour < 21:
            return "evening", "around 6–9 PM"
        else:
            return "night", "around 9–11 PM"
    
    
    @staticmethod
    async def best_writing_time(user_id: str):
        entries = get_user_entries_raw_7_days(user_id)

        if not entries:
            return {"message": "Not enough entries in the last 7 days to detect writing time."}
        pakistan_tz = ZoneInfo("Asia/Karachi")
        hours = [
            parse_datetime(e.get("created_at"))
            .astimezone(pakistan_tz)
            .hour
            for e in entries
            if parse_datetime(e.get("created_at")) is not None
        ]
        most_common_hour = Counter(hours).most_common(1)[0][0]

        period, time_range = InsightsService.get_time_bucket(most_common_hour)

        # Prompt Gemini to generate a personalized message
        prompt = f"""
You are a journaling assistant.


The user usually writes in the {period}, {time_range}.
Write ONE short friendly sentence (max 15 words).

You MUST naturally mention BOTH:
- the period ({period})
- the time range ({time_range})

Return ONLY valid JSON:
{{"message": "..."}}
"""

        result = await GeminiService.generate_json(prompt)
        return {
        
        "message": result.get("message")
        if result else f"You’re most active in the {period}, {time_range}."
    }

    '''if not hours:
            return {
                "time_range": "Unknown",
                "message": "Not enough data yet."
            }

        most_common = Counter(hours).most_common(1)[0][0]

        if 18 <= most_common <= 23:
            return {
                "time_range": "8–11 PM",
                "message": "You're most active in the evenings, around 8–11 PM."
            }
        elif 6 <= most_common < 12:
            return {
                "time_range": "Morning",
                "message": "You usually write in the mornings."
            }
        else:
            return {
                "time_range": "Afternoon",
                "message": "You tend to write during the afternoon."
        }'''
            
            
    @staticmethod
    async def build_insights(entries: list, signals: dict):
        """
        AI-powered monthly summary
        """
        ai_summary_dict = await InsightsAIService.generate_ai_summary(
            entries=entries,
            signals=signals
    )
        return ai_summary_dict