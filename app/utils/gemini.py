# app/utils/gemini.py
from google import genai
import asyncio
from app.core.config import settings

class GeminiService:
    @staticmethod
    async def generate_response(messages):
        """
        Generate AI response from messages.
        """
        # Build prompt with clear sections
        prompt = ""
        for msg in messages:
            role = msg["role"].upper()
            if role == "SYSTEM":
                prompt += f"[{role}]\n{msg['content']}\n\n"
            elif role in ["USER", "ASSISTANT"]:
                prompt += f"{role}: {msg['content']}\n\n"

        def blocking_generate():
            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            return response.text

        ai_text = await asyncio.to_thread(blocking_generate)
        return ai_text.strip()
