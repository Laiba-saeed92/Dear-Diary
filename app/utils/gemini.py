from email.mime import text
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
        text = await GeminiService.generate_response(
         [{"role": "user", "content": prompt}]
    )

        if not text:
            return None

    # Try object first {}
        obj_match = re.search(r"\{.*?\}", text, re.DOTALL)
        if obj_match:
            try:
                return json.loads(obj_match.group())
            except json.JSONDecodeError:
                pass
    # Fallback: try array []
        arr_match = re.search(r"\[.*?\]", text, re.DOTALL)
        if arr_match:
            try:
                return json.loads(arr_match.group())
            except json.JSONDecodeError:
                pass
        return None



    @staticmethod
    async def refine_query_with_history(
        *,
        query: str,
        recent_history: list
    ) -> str:
        """
        Refine a query using recent chat history.
        This is ONLY called when recent history exists.
        """

        history_text = "\n".join(
            f"{m['role']}: {m['content']}"
            for m in recent_history
        )

        prompt = f"""
You help retrieve relevant diary entries.

User query:
"{query}"

Recent conversation history:
{history_text}

Instructions:
- Decide whether the history is required to understand the query.
- If required, rewrite the query using the minimum necessary context.
- If not required, return the original query unchanged.
- Return ONLY the final query text.
"""

        refined_query = await GeminiService.generate_response([
            {"role": "user", "content": prompt}
        ])

        return refined_query.strip()

