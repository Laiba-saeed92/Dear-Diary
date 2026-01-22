from app.core.config import settings
import google.generativeai as genai

genai.configure(api_key=settings.GEMINI_API_KEY)

class EmbeddingService:
    model = "models/text-embedding-004"

    @staticmethod
    async def embed(text: str) -> list[float]:
        """Return embedding vector for a text"""
        response = genai.embed_content(model=EmbeddingService.model, content=text)
        return response["embedding"]
