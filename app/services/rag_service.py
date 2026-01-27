from app.services.vector_service import VectorService

class RAGService:

    @staticmethod
    async def retrieve(*, user_id: str, query: str, top_k: int = 5) -> dict:
        """Return top_k relevant user memories"""
        chunks = await VectorService.similarity_search(user_id=user_id, query=query, top_k=top_k)
        if not chunks:
            return {"context": "No relevant memory found."}
        context = "\n".join(f"- {c}" for c in chunks)
        return {"context": context}
