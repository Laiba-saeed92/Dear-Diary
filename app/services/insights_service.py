from typing import List, Dict
from datetime import datetime, timedelta
from collections import Counter
from app.db.json_storage import json_storage

class InsightsService:
    async def get_mood_analytics(self, user_id: str) -> Dict:
        """Get mood analytics for a user"""
        entries = json_storage.get_entries_by_user(user_id)
        moods = [e.get("mood") for e in entries if e.get("mood")]
        mood_counts = Counter(moods)
        
        return {
            "total_entries": len(entries),
            "mood_distribution": dict(mood_counts),
            "most_common_mood": mood_counts.most_common(1)[0][0] if mood_counts else None
        }
    
    async def get_writing_streak(self, user_id: str) -> Dict:
        """Calculate writing streak"""
        entries = json_storage.get_entries_by_user(user_id)
        if not entries:
            return {"current_streak": 0, "longest_streak": 0, "total_entries": 0}
        
        # Parse dates and sort
        dates = []
        for e in entries:
            if e.get("date"):
                try:
                    dates.append(datetime.strptime(e["date"], "%Y-%m-%d"))
                except:
                    continue
        
        dates = sorted(set(dates))
        
        if not dates:
            return {"current_streak": 0, "longest_streak": 0, "total_entries": len(entries)}
        
        # Calculate current streak
        current_streak = 0
        today = datetime.now().date()
        check_date = today
        
        for date in reversed(dates):
            if date.date() == check_date:
                current_streak += 1
                check_date -= timedelta(days=1)
            elif date.date() < check_date:
                break
        
        # Calculate longest streak
        longest_streak = 1
        current_chain = 1
        
        for i in range(1, len(dates)):
            if (dates[i].date() - dates[i-1].date()).days == 1:
                current_chain += 1
                longest_streak = max(longest_streak, current_chain)
            else:
                current_chain = 1
        
        return {
            "current_streak": current_streak,
            "longest_streak": longest_streak,
            "total_entries": len(entries)
        }
    
    async def get_tag_analytics(self, user_id: str) -> Dict:
        """Get tag usage analytics"""
        entries = json_storage.get_entries_by_user(user_id)
        all_tags = []
        for entry in entries:
            tags = entry.get("tags", [])
            all_tags.extend(tags)
        
        tag_counts = Counter(all_tags)
        
        return {
            "total_tags": len(set(all_tags)),
            "tag_frequency": dict(tag_counts.most_common(10))
        }
    
    async def get_time_analytics(self, user_id: str) -> Dict:
        """Get time-based writing analytics"""
        entries = json_storage.get_entries_by_user(user_id)
        
        # Count entries by month
        monthly_counts = {}
        for entry in entries:
            if entry.get("date"):
                month = entry["date"][:7]  # YYYY-MM
                monthly_counts[month] = monthly_counts.get(month, 0) + 1
        
        return {
            "monthly_distribution": monthly_counts,
            "total_months_active": len(monthly_counts)
        }
    
    async def get_voice_analytics(self, user_id: str) -> Dict:
        """Get voice entry analytics"""
        entries = json_storage.get_entries_by_user(user_id)
        voice_entries = [e for e in entries if e.get("has_voice")]
        text_entries = [e for e in entries if not e.get("has_voice")]
        
        total = len(entries)
        return {
            "total_voice_entries": len(voice_entries),
            "total_text_entries": len(text_entries),
            "voice_percentage": (len(voice_entries) / total * 100) if total > 0 else 0
        }

insights_service = InsightsService()