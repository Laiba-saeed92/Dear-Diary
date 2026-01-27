from datetime import datetime, timedelta
from typing import List
from app.utils.gemini import GeminiService

class InsightsAIService:

    @staticmethod
    async def generate_ai_summary(entries: List[dict], signals: dict) -> dict:
        """
        LLM-based monthly insight summary
        """

        if not entries:
            return {"summary": "Not enough entries to generate insights yet."}

        # 🔹 Take recent entries only (context-safe)
        recent_entries = sorted(
            entries, key=lambda e: e["created_at"], reverse=True
        )[:10]

        entry_snippets = [
            f"- {e['content'][:300]}" for e in recent_entries
        ]

        prompt = f"""
You are a reflective diary assistant.

Based on the user's recent diary entries and behavioral signals,
write a warm, human-like monthly summary.

Behavioral Signals:
- Dominant mood: {signals.get("dominant_mood")}
- Common themes: {", ".join(signals.get("top_themes", []))}
- Best writing time: {signals.get("best_time")}
- Total entries this period: {signals.get("entry_count")}

Recent Diary Excerpts:
{chr(10).join(entry_snippets)}

Guidelines:
- Be empathetic and natural
- Do not repeat raw stats
- Reflect emotional patterns and habits
- 4–6 sentences maximum
"""

        messages = [
            {"role": "system", "content": "You summarize diary insights thoughtfully."},
            {"role": "user", "content": prompt}
        ]

        summary_text = await GeminiService.generate_response(messages)

        return {"summary": summary_text}
