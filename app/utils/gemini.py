from google import genai
import asyncio
from app.core.config import settings

class GeminiService:
    
    @staticmethod
    async def generate_response(messages):
        """
        Generate AI response from a list of messages.
        Each message is a dict with 'role' and 'content'.
        """
        # Build a single prompt string from chat history
        prompt = ""
        for msg in messages:
            role = msg["role"].upper()
            prompt += f"[{role}]\n{msg['content']}\n\n"

        # Blocking call to Gemini API (run in a thread to keep async)
        def blocking_generate():
            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            response = client.models.generate_content(
                model="gemini-2.5-flash",  # latest recommended model
                contents=prompt
            )
            return response.text

        # Run the blocking call asynchronously
        ai_text = await asyncio.to_thread(blocking_generate)

        return ai_text.strip()

