from typing import List, Dict, Optional
from datetime import datetime
import uuid

class HistoryService:
    def __init__(self):
        self._history = []  # In-memory history (can be moved to JSON storage)
    
    async def create_history_entry(self, user_id: str, action: str, entry_id: Optional[str] = None, metadata: Optional[Dict] = None) -> Dict:
        """Create a history entry"""
        history_id = f"history_{uuid.uuid4().hex[:8]}"
        now = datetime.utcnow().isoformat() + "Z"
        
        history_entry = {
            "id": history_id,
            "user_id": user_id,
            "action": action,
            "entry_id": entry_id,
            "timestamp": now,
            "metadata": metadata or {}
        }
        
        self._history.append(history_entry)
        return history_entry
    
    async def get_user_history(self, user_id: str, limit: int = 50) -> List[Dict]:
        """Get history for a user"""
        user_history = [h for h in self._history if h.get("user_id") == user_id]
        return sorted(user_history, key=lambda x: x["timestamp"], reverse=True)[:limit]
    
    async def get_entry_history(self, entry_id: str) -> List[Dict]:
        """Get history for a specific entry"""
        entry_history = [h for h in self._history if h.get("entry_id") == entry_id]
        return sorted(entry_history, key=lambda x: x["timestamp"], reverse=True)

history_service = HistoryService()