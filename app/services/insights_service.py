from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import List
import re
from collections import Counter
from app.services.insights_ai_service import InsightsAIService
from datetime import datetime
from app.models.insights import Overview, AiSummary, MonthlyReport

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
    def overview(entries: List[dict]):
        today = datetime.utcnow().date()

        dates = {
            parse_datetime(e["created_at"]).date()
            for e in entries
            if e.get("created_at") and parse_datetime(e["created_at"])
        }


        streak = 0
        current = today
        for d in dates:
            if d == current:
                streak += 1
                current -= timedelta(days=1)
            else:
                break

        this_month = sum(
            1
            for e in entries
            if (dt := parse_datetime(e.get("created_at")))
            and dt.month == today.month
            and dt.year == today.year
        )

        return {
            "total_entries": len(entries),
            "day_streak": streak,
            "entries_this_month": this_month
        }
        
        
        
    @staticmethod
    def mood_distribution(entries, page, page_size):
        counter = Counter(
            (e.get("mood"), e.get("emoji")) for e in entries if e.get("mood")
        )

        total = sum(counter.values()) or 1

        items = [
            {
                "mood": mood,
                "emoji": emoji,
                "percentage": round((count / total) * 100)
            }
            for (mood, emoji), count in counter.items()
        ]

        start = (page - 1) * page_size
        end = start + page_size

        return {
            "items": items[start:end],
            "page": page,
            "page_size": page_size,
            "total_moods": len(items)
        }
        
    
    @staticmethod
    def mood_trend(entries):
        last_7_days = datetime.utcnow() - timedelta(days=7)

        recent = [
            e
            for e in entries
            if (dt := parse_datetime(e.get("created_at")))
            and dt.replace(tzinfo=None) >= last_7_days
        ]
    
        mood_scores = {
            "Happy": 3,
            "Calm": 2,
            "Neutral": 1,
            "Stressed": -1,
            "Sad": -2
        }

        score = sum(mood_scores.get(e.get("mood"), 0) for e in recent)

        if score > 0:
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
    @staticmethod
    def common_themes(entries):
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

        # Remove themes with zero mentions
        counter = Counter({k: v for k, v in counter.items() if v > 0})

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
            "themes": theme_names,
            "message": message
        }
    
    
    @staticmethod
    def best_writing_time(entries):
        hours = [
            parse_datetime(e.get("created_at")).hour
            for e in entries
            if parse_datetime(e.get("created_at")) is not None
    ]

        if not hours:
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
            }
            
            
    @staticmethod
    async def build_insights(entries: list, signals: dict) -> MonthlyReport:
        moods = Counter(e.get("mood") for e in entries if e.get("mood"))
        dominant_mood = moods.most_common(1)[0][0] if moods else "balanced"

        themes = ["work", "family", "stress", "relaxation", "learning"]
        text = " ".join(e["content"].lower() for e in entries)
        top_themes = [t for t in themes if t in text][:3]

        hours = [
            parse_datetime(e.get("created_at")).hour
            for e in entries
            if parse_datetime(e.get("created_at")) is not None
        ]

# Find the hour with the most entries
        best_hour = max(set(hours), key=hours.count) if hours else None

        signals = {
            "dominant_mood": dominant_mood,
            "top_themes": top_themes,
            "best_time": f"{best_hour}:00" if best_hour else "varied",
            "entry_count": len(entries)
        }

        ai_summary_dict  = await InsightsAIService.generate_ai_summary(entries, signals)

        return ai_summary_dict