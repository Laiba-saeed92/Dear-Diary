"""
Embeddings service for diary entries
Creates embeddings using OpenAI and stores them for vector search
Includes retriever functionality for semantic search
"""
from typing import List, Dict, Optional
import json
from pathlib import Path
from openai import OpenAI
from app.core.config import settings
import numpy as np

class EmbeddingsService:
    def __init__(self):
        if settings.OPENAI_API_KEY:
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        else:
            self.client = None
        self.embeddings_file = Path("test_data/embeddings.json")
        self._ensure_embeddings_file()
    
    def _ensure_embeddings_file(self):
        """Create embeddings file if it doesn't exist"""
        self.embeddings_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.embeddings_file.exists():
            with open(self.embeddings_file, 'w') as f:
                json.dump({"embeddings": []}, f, indent=2)
    
    def _load_embeddings(self) -> Dict:
        """Load embeddings from JSON file"""
        try:
            with open(self.embeddings_file, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self._ensure_embeddings_file()
            with open(self.embeddings_file, 'r') as f:
                return json.load(f)
    
    def _save_embeddings(self, data: Dict):
        """Save embeddings to JSON file"""
        with open(self.embeddings_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    async def create_embedding(self, text: str) -> List[float]:
        """Create embedding for a text using OpenAI"""
        if not self.client:
            raise ValueError("OpenAI API key not configured")
        
        try:
            response = self.client.embeddings.create(
                model=settings.EMBEDDING_MODEL,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            raise Exception(f"Error creating embedding: {str(e)}")
    
    async def store_embedding(
        self,
        entry_id: str,
        text: str,
        embedding: List[float],
        metadata: Optional[Dict] = None
    ):
        """Store embedding for a diary entry"""
        data = self._load_embeddings()
        embeddings_list = data.get("embeddings", [])
        
        # Remove existing embedding for this entry if it exists
        embeddings_list = [e for e in embeddings_list if e.get("entry_id") != entry_id]
        
        # Add new embedding
        embedding_entry = {
            "entry_id": entry_id,
            "text": text[:500],  # Store first 500 chars for reference
            "embedding": embedding,
            "metadata": metadata or {}
        }
        embeddings_list.append(embedding_entry)
        data["embeddings"] = embeddings_list
        self._save_embeddings(data)
    
    async def get_embedding(self, entry_id: str) -> Optional[List[float]]:
        """Get embedding for a specific entry"""
        data = self._load_embeddings()
        embeddings = data.get("embeddings", [])
        entry = next((e for e in embeddings if e.get("entry_id") == entry_id), None)
        return entry.get("embedding") if entry else None
    
    async def create_and_store_embedding(
        self,
        entry_id: str,
        text: str,
        metadata: Optional[Dict] = None
    ):
        """Create and store embedding in one step"""
        embedding = await self.create_embedding(text)
        await self.store_embedding(entry_id, text, embedding, metadata)
        return embedding
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(dot_product / (norm1 * norm2))
    
    async def find_similar_entries(
        self,
        query_text: str,
        limit: int = 5,
        similarity_threshold: float = 0.0
    ) -> List[Dict]:
        """
        Retriever: Find similar entries using cosine similarity
        Returns entries sorted by similarity score
        """
        if not self.client:
            return []
        
        try:
            # Create embedding for query
            query_embedding = await self.create_embedding(query_text)
            query_vec = np.array(query_embedding)
            
            # Load all stored embeddings
            data = self._load_embeddings()
            stored_embeddings = data.get("embeddings", [])
            
            if not stored_embeddings:
                return []
            
            # Calculate cosine similarity for each stored embedding
            similarities = []
            for entry in stored_embeddings:
                entry_vec = np.array(entry["embedding"])
                similarity = self._cosine_similarity(query_vec, entry_vec)
                
                # Only include entries above threshold
                if similarity >= similarity_threshold:
                    similarities.append({
                        "entry_id": entry["entry_id"],
                        "similarity": similarity,
                        "text": entry.get("text", ""),
                        "metadata": entry.get("metadata", {})
                    })
            
            # Sort by similarity (highest first) and return top results
            similarities.sort(key=lambda x: x["similarity"], reverse=True)
            return similarities[:limit]
        
        except Exception as e:
            print(f"Error in find_similar_entries: {str(e)}")
            return []
    
    async def delete_embedding(self, entry_id: str):
        """Delete embedding for an entry"""
        data = self._load_embeddings()
        embeddings_list = data.get("embeddings", [])
        data["embeddings"] = [e for e in embeddings_list if e.get("entry_id") != entry_id]
        self._save_embeddings(data)
    
    async def get_all_embeddings(self) -> List[Dict]:
        """Get all stored embeddings (for debugging/monitoring)"""
        data = self._load_embeddings()
        return data.get("embeddings", [])

# Create singleton instance
embeddings_service = EmbeddingsService()