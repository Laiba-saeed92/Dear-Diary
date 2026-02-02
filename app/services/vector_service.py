import faiss
import numpy as np
import asyncio
from app.db.database import vector_collection
from app.utils.embeddings import EmbeddingService
from app.core.config import settings
from app.db.json_storage import json_storage



# app/services/vector_service.py

def normalize_metadata(user_id: str, entry_id: str, chunk_index: int) -> dict:
    return {
        "user_id": str(user_id),
        "entry_id": str(entry_id),
        "chunk_index": chunk_index
    }

class VectorService:
    _indices: dict[str, faiss.IndexFlatIP] = {}
    _dimension = 3072  # Gemini embedding size

    @classmethod
    async def rebuild_index(cls, user_id: str):
        vectors = await asyncio.to_thread(
            lambda: list(vector_collection.find({"user_id": str(user_id)}))
    )

        index = faiss.IndexFlatIP(cls._dimension)

    # SAFETY FILTER
        valid_vectors = [v for v in vectors if "embedding" in v]

        if not valid_vectors:
            print("No valid vectors found in Mongo")
            cls._indices[user_id] = index
            return

        embeddings = np.asarray(
            [v["embedding"] for v in valid_vectors],
            dtype="float32"
    )

        index.add(embeddings)
        cls._indices[user_id] = index

        print(f"FAISS rebuilt for user {user_id}, total vectors: {index.ntotal}")


    @classmethod
    def get_index(cls, user_id: str):
        """
        Return the FAISS index for a specific user.
        If it doesn't exist, create a new empty one.
        """
        if user_id not in cls._indices:
            cls._indices[user_id] = faiss.IndexFlatIP(cls._dimension)
        return cls._indices[user_id]
        

    @classmethod
    async def add_embeddings(cls,*,embedding: list[float], text: str, user_id: str, entry_id: str,chunk_index: int):
        
        metadata = normalize_metadata(user_id, entry_id, chunk_index)
        """Add embedding to FAISS and MongoDB"""
        if isinstance(embedding[0], list):
            embedding = embedding[0]
        
        print(embedding)    


        vector = np.asarray(embedding, dtype="float32").reshape(1, -1)
        faiss.normalize_L2(vector)
        print("FAISS DEBUG →","vector shape:", vector.shape,"expected dim:", cls._dimension)
        index = cls.get_index(metadata["user_id"])
        print("inserting vector into FAISS index for user:", metadata["user_id"])
        print("index before adding vector, total vectors:", index)
        index.add(vector)
        faiss_id = index.ntotal - 1
        
        embedding_to_save = (
            embedding.flatten().tolist()
            if isinstance(embedding, np.ndarray)
            else list(embedding)
        )

        doc = {**metadata, "text": text, "faiss_id": faiss_id, "embedding": embedding_to_save}


        if settings.USE_MONGODB:
            await asyncio.to_thread(vector_collection.insert_one, doc)
        else:
            json_storage.create_vector(doc)

        print("Inserting vector for user :", metadata, text[:60])
        
        
        
    @classmethod
    def delete_embeddings(cls, entry_id: str, user_id: str):
        """
        Delete all vectors related to a specific entry.
        """
        result = vector_collection.delete_many({"entry_id": str(entry_id)})
        print(f"Deleted {result.deleted_count} embeddings for entry {entry_id}")
        cls._indices.pop(str(user_id), None)
        
    

    @classmethod
    async def similarity_search(cls, *, user_id: str, query: str, top_k: int = 5, filters: dict | None = None) -> list[str]:
        """Retrieve top_k relevant chunks for a query"""
        embedding = await EmbeddingService.embed(query)
        if isinstance(embedding[0], list):
            embedding = embedding[0]

        vector = np.asarray(embedding, dtype="float32").reshape(1, -1)
        faiss.normalize_L2(vector) 
        if user_id not in cls._indices or cls._indices[user_id].ntotal == 0:
         await cls.rebuild_index(user_id)

        index = cls._indices[user_id]

        #index = cls.get_index(user_id)

        # Rebuild index if empty
        # Rebuild per-user index if empty
        if index.ntotal == 0:
            await cls.rebuild_index(user_id)
            index = cls.get_index(user_id)
            if index.ntotal == 0:
                return []

        # Search FAISS
        _, indices = index.search(vector, top_k)
        faiss_ids = indices[0].tolist()

        mongo_filter = {"user_id": user_id, "faiss_id": {"$in": faiss_ids}}
        if filters:
            mongo_filter.update(filters)

        if settings.USE_MONGODB:
            results = await asyncio.to_thread(lambda: list(vector_collection.find(mongo_filter)))
        else:
            results = json_storage.find_vectors(lambda v: v["user_id"] == user_id)

        return [doc["text"] for doc in results]
