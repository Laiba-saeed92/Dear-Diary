from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from app.api.deps import get_current_active_user
from app.models.user import User
from app.services.assistant_service import assistant_service

router = APIRouter()

class AssistantQuery(BaseModel):
    query: str
    context_entry_ids: Optional[List[str]] = None
    use_semantic_search: bool = True
    max_context_entries: int = 5

class TagSuggestionRequest(BaseModel):
    content: str

class SearchQuery(BaseModel):
    query: str
    limit: int = 5

@router.post("/chat")
async def chat_with_assistant(
    request: AssistantQuery,
    current_user: User = Depends(get_current_active_user)
):
    """
    Chat with AI assistant about diary entries
    Can use semantic search to find relevant entries automatically
    """
    response = await assistant_service.chat_with_assistant(
        user_id=current_user.id,
        query=request.query,
        context_entry_ids=request.context_entry_ids,
        use_semantic_search=request.use_semantic_search,
        max_context_entries=request.max_context_entries
    )
    
    return {"response": response}

@router.post("/suggest-tags")
async def suggest_tags(
    request: TagSuggestionRequest,
    current_user: User = Depends(get_current_active_user)
):
    """Get AI-suggested tags for diary entry content"""
    tags = await assistant_service.suggest_tags(request.content)
    return {"tags": tags}

@router.post("/summarize")
async def summarize_entries(
    entry_ids: List[str],
    current_user: User = Depends(get_current_active_user)
):
    """Summarize multiple diary entries"""
    if not entry_ids:
        raise HTTPException(status_code=400, detail="entry_ids cannot be empty")
    
    summary = await assistant_service.summarize_entries(
        user_id=current_user.id,
        entry_ids=entry_ids
    )
    
    return {"summary": summary}

@router.post("/search")
async def search_similar_entries(
    request: SearchQuery,
    current_user: User = Depends(get_current_active_user)
):
    """
    Search for similar diary entries using semantic search (RAG)
    Returns entries sorted by relevance
    """
    results = await assistant_service.find_similar_entries(
        user_id=current_user.id,
        query=request.query,
        limit=request.limit
    )
    
    return {
        "query": request.query,
        "results": results,
        "count": len(results)
    }
    