from typing import List, Dict, Optional
from app.db.json_storage import json_storage
from openai import OpenAI
from app.core.config import settings

class AIAssistant:
    def __init__(self):
        if settings.OPENAI_API_KEY:
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        else:
            self.client = None
        
        # Context size limits (for gpt-3.5-turbo: ~4096 tokens total, ~3000 for input)
        self.MAX_INPUT_TOKENS = 2500  # Leave room for system message and response
        self.MAX_CHARS_PER_ENTRY = 800  # Rough limit per entry
        self.APPROX_CHARS_PER_TOKEN = 4  # Rough estimation: 1 token ≈ 4 characters
    
    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count from text (rough approximation)"""
        return len(text) // self.APPROX_CHARS_PER_TOKEN
    
    def _truncate_text(self, text: str, max_tokens: int) -> str:
        """Truncate text to fit within token limit"""
        max_chars = max_tokens * self.APPROX_CHARS_PER_TOKEN
        if len(text) <= max_chars:
            return text
        return text[:max_chars] + "..."
    
    def _prepare_entries_for_context(
        self,
        entries: List[Dict],
        max_tokens: int
    ) -> str:
        """
        Prepare entries for context, ensuring we stay within token limits
        Uses intelligent truncation and prioritization
        """
        combined_parts = []
        current_tokens = 0
        
        for i, entry in enumerate(entries):
            date = entry.get('date', 'unknown')
            title = entry.get('title', '')
            content = entry.get('content', '')
            
            # Format entry
            entry_text = f"Entry {i+1} ({date})"
            if title:
                entry_text += f" - {title}"
            entry_text += f": {content}"
            
            # Limit individual entry size
            entry_text = entry_text[:self.MAX_CHARS_PER_ENTRY] + ("..." if len(entry_text) > self.MAX_CHARS_PER_ENTRY else "")
            
            entry_tokens = self._estimate_tokens(entry_text)
            
            # Check if adding this entry would exceed limit
            if current_tokens + entry_tokens > max_tokens:
                # Try to fit at least a truncated version
                remaining_tokens = max_tokens - current_tokens
                if remaining_tokens > 50:  # Only if we have meaningful space left
                    truncated_entry = self._truncate_text(entry_text, remaining_tokens - 10)
                    combined_parts.append(truncated_entry)
                break
            
            combined_parts.append(entry_text)
            current_tokens += entry_tokens
        
        return "\n\n".join(combined_parts)
    
    async def generate_response(self, user_id: str, query: str, context_entries: Optional[List[Dict]] = None) -> str:
        """Generate AI response based on user query and diary context"""
        if not self.client:
            return "AI assistant is not configured. Please set OPENAI_API_KEY in settings."
        
        # Get recent entries for context
        if context_entries is None:
            entries = json_storage.get_entries_by_user(user_id)[-5:]  # Last 5 entries
        else:
            entries = context_entries
        
        # Prepare context with token limits
        context = self._prepare_entries_for_context(entries, self.MAX_INPUT_TOKENS - 200)  # Reserve tokens for query
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful diary assistant. Help users understand their writing patterns, provide insights, and answer questions about their diary entries."
                    },
                    {
                        "role": "user",
                        "content": f"Based on these diary entries:\n{context}\n\nUser question: {query}"
                    }
                ],
                max_tokens=500,
                temperature=0.7
            )
            
            return response.choices[0].message.content
        except Exception as e:
            return f"Error generating response: {str(e)}"
    
    async def suggest_tags(self, content: str) -> List[str]:
        """Suggest tags based on diary entry content"""
        if not self.client:
            return []
        
        # Limit content size for tag suggestion
        limited_content = content[:500]
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system",
                        "content": "Suggest 3-5 relevant tags for a diary entry. Return only comma-separated tags, no other text."
                    },
                    {
                        "role": "user",
                        "content": f"Suggest tags for this diary entry: {limited_content}"
                    }
                ],
                max_tokens=50,
                temperature=0.3
            )
            
            tags_text = response.choices[0].message.content.strip()
            tags = [tag.strip() for tag in tags_text.split(",")]
            return tags[:5]  # Limit to 5 tags
        except Exception as e:
            return []
    
    async def _summarize_chunk(self, entries: List[Dict], chunk_number: int = None) -> str:
        """Summarize a chunk of entries (internal helper)"""
        context = self._prepare_entries_for_context(entries, self.MAX_INPUT_TOKENS - 100)
        
        chunk_label = f" (Part {chunk_number})" if chunk_number else ""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system",
                        "content": "You are summarizing diary entries. Provide a concise, insightful summary that captures the main themes, emotions, and events."
                    },
                    {
                        "role": "user",
                        "content": f"Summarize these diary entries{chunk_label}:\n\n{context}"
                    }
                ],
                max_tokens=500,
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error summarizing chunk: {str(e)}"
    
    async def summarize_entries(self, entries: List[Dict]) -> str:
        """
        Generate a summary of multiple diary entries
        Uses chunked summarization for large sets of entries
        """
        if not self.client or not entries:
            return "Unable to generate summary."
        
        # If entries are few and small, summarize directly
        total_content_length = sum(
            len(e.get('content', '')) + len(e.get('title', ''))
            for e in entries
        )
        estimated_tokens = self._estimate_tokens(str(entries))
        
        if estimated_tokens <= self.MAX_INPUT_TOKENS and len(entries) <= 10:
            # Can fit in one request
            context = self._prepare_entries_for_context(entries, self.MAX_INPUT_TOKENS - 100)
            
            try:
                response = self.client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {
                            "role": "system",
                            "content": "Summarize these diary entries in a thoughtful and insightful way. Capture main themes, emotions, patterns, and significant events."
                        },
                        {
                            "role": "user",
                            "content": f"Summarize these {len(entries)} diary entries:\n\n{context}"
                        }
                    ],
                    max_tokens=800,
                    temperature=0.7
                )
                return response.choices[0].message.content
            except Exception as e:
                return f"Error generating summary: {str(e)}"
        else:
            # Too many entries - use chunked/recursive summarization
            try:
                # Split entries into chunks
                chunk_size = 5  # Summarize 5 entries at a time
                chunk_summaries = []
                
                for i in range(0, len(entries), chunk_size):
                    chunk = entries[i:i + chunk_size]
                    chunk_summary = await self._summarize_chunk(chunk, chunk_number=(i // chunk_size) + 1)
                    chunk_summaries.append(chunk_summary)
                
                # If we have multiple chunks, summarize the summaries
                if len(chunk_summaries) > 1:
                    # Combine chunk summaries into final summary
                    combined_summaries = "\n\n".join([
                        f"Summary {i+1}:\n{summary}"
                        for i, summary in enumerate(chunk_summaries)
                    ])
                    
                    # Final summary of summaries
                    try:
                        response = self.client.chat.completions.create(
                            model="gpt-3.5-turbo",
                            messages=[
                                {
                                    "role": "system",
                                    "content": "You are creating a final comprehensive summary from multiple partial summaries of diary entries. Combine them into one cohesive, insightful summary."
                                },
                                {
                                    "role": "user",
                                    "content": f"Create a final comprehensive summary from these partial summaries of {len(entries)} diary entries:\n\n{combined_summaries}"
                                }
                            ],
                            max_tokens=1000,
                            temperature=0.7
                        )
                        return response.choices[0].message.content
                    except Exception as e:
                        # Fallback: return combined summaries
                        return "\n\n".join(chunk_summaries)
                else:
                    # Only one chunk, return its summary
                    return chunk_summaries[0] if chunk_summaries else "Unable to generate summary."
                    
            except Exception as e:
                return f"Error generating summary: {str(e)}"

assistant = AIAssistant()