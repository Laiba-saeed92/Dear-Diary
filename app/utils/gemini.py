import re, json
import asyncio
from google import genai
from app.core.config import settings

class GeminiService:
    @staticmethod
    async def generate_response(messages):
        prompt = ""
        for msg in messages:
            role = msg["role"].upper()
            prompt += f"{role}: {msg['content']}\n\n"
        def blocking_generate():
            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            return client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            ).text
        return await asyncio.to_thread(blocking_generate)

    @staticmethod
    async def generate_json(prompt: str):
        text = await GeminiService.generate_response([{"role":"user","content":prompt}])
        if not text:
            return []
        match = re.search(r"\[.*\]", text, re.DOTALL)
        if not match:
            return []
        try:
            data = json.loads(match.group())
            return data if isinstance(data, list) else []
        except json.JSONDecodeError:
            return []
