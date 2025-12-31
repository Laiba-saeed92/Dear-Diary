"""
Assistant Service - Business logic for AI assistant features
"""
from typing import List, Dict, Optional
from app.AI.assistant import assistant
from app.AI.embeddings import embeddings_service
from app.db.json_storage import json_storage

class AssistantService:
    async def chat_with_assistant(
        self,
        user_id: str,
        query: str,
        context_entry_ids: Optional[List[str]] = None,
        use_semantic_search: bool = True,
        max_context_entries: int = 5
    ) -> str:
        """
        Chat with AI assistant about diary entries
        Can use semantic search to find relevant entries
        """
        context_entries = None
        
        if context_entry_ids:
            # Use provided entry IDs
            context_entries = [
                json_storage.get_entry_by_id(eid)
                for eid in context_entry_ids
            ]
            context_entries = [e for e in context_entries if e and e.get("user_id") == user_id]
        elif use_semantic_search:
            # Use semantic search to find relevant entries
            try:
                similar_entries = await embeddings_service.find_similar_entries(
                    query_text=query,
                    limit=max_context_entries
                )
                # Get full entry data
                context_entries = []
                for similar in similar_entries:
                    entry = json_storage.get_entry_by_id(similar["entry_id"])
                    if entry and entry.get("user_id") == user_id:
                        context_entries.append(entry)
            except Exception as e:
                # Fallback to recent entries if semantic search fails
                entries = json_storage.get_entries_by_user(user_id)[-max_context_entries:]
                context_entries = entries
        else:
            # Use recent entries
            entries = json_storage.get_entries_by_user(user_id)[-max_context_entries:]
            context_entries = entries
        
        response = await assistant.generate_response(
            user_id=user_id,
            query=query,
            context_entries=context_entries
        )
        
        return response
    
    async def suggest_tags(self, content: str) -> List[str]:
        """Get AI-suggested tags for diary entry content"""
        return await assistant.suggest_tags(content)
    
    async def summarize_entries(
        self,
        user_id: str,
        entry_ids: List[str],
        max_entries: Optional[int] = None
    ) -> str:
        """
        Summarize multiple diary entries for a user
        Automatically handles context size limits
        """
        entries = [
            json_storage.get_entry_by_id(eid)
            for eid in entry_ids
        ]
        entries = [e for e in entries if e and e.get("user_id") == user_id]
        
        if not entries:
            return "No valid entries found to summarize."
        
        # Limit entries if requested
        if max_entries and len(entries) > max_entries:
            entries = entries[:max_entries]
        
        return await assistant.summarize_entries(entries)
    
    async def find_similar_entries(
        self,
        user_id: str,
        query: str,
        limit: int = 5
    ) -> List[Dict]:
        """Find similar diary entries using semantic search"""
        try:
            similar_entries = await embeddings_service.find_similar_entries(
                query_text=query,
                limit=limit * 2  # Get more to filter by user
            )
            
            # Filter by user and get full entry data
            results = []
            for similar in similar_entries:
                entry = json_storage.get_entry_by_id(similar["entry_id"])
                if entry and entry.get("user_id") == user_id:
                    results.append({
                        "entry": entry,
                        "similarity": similar["similarity"]
                    })
                    if len(results) >= limit:
                        break
            
            return results
        except Exception as e:
            return []
    
    async def create_entry_embedding(self, entry_id: str, text: str):
        """Create and store embedding for a diary entry"""
        try:
            await embeddings_service.create_and_store_embedding(
                entry_id=entry_id,
                text=text
            )
        except Exception as e:
            # Silently fail if embeddings not configured
            pass

assistant_service = AssistantService()