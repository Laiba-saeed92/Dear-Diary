# app/db/json_storage.py
import json
import os
from threading import Lock

DATA_FILE = "data.json"

class JSONStorage:
    """
    A simple JSON-based storage to mimic MongoDB collections.
    Stores entries, chats, vectors, and conversations in one file.
    Thread-safe with a lock for concurrent writes.
    """
    def __init__(self):
        self.lock = Lock()
        # Initialize data file if it doesn't exist
        if not os.path.exists(DATA_FILE):
            with open(DATA_FILE, "w") as f:
                json.dump({
                    "entries": [],
                    "chats": [],
                    "vectors": [],
                    "conversations": []
                }, f)

    def _load_data(self):
        with self.lock:
            with open(DATA_FILE, "r") as f:
                return json.load(f)

    def _save_data(self, data):
        with self.lock:
            with open(DATA_FILE, "w") as f:
                json.dump(data, f, indent=2)

    # ----------------- Entry Methods -----------------
    def create_entry(self, entry: dict) -> dict:
        data = self._load_data()
        entry["_id"] = str(len(data["entries"]) + 1)
        data["entries"].append(entry)
        self._save_data(data)
        return entry

    def get_entries(self, user_id: str):
        data = self._load_data()
        return [e for e in data["entries"] if e["user_id"] == user_id]

    # ----------------- Chat Methods -----------------
    def create_chat(self, chat: dict) -> dict:
        data = self._load_data()
        chat["_id"] = str(len(data["chats"]) + 1)
        data["chats"].append(chat)
        self._save_data(data)
        return chat

    def get_chats(self, conversation_id: str):
        data = self._load_data()
        return [c for c in data["chats"] if c["conversation_id"] == conversation_id]

    # ----------------- Vector Methods -----------------
    def add_vector(self, vector_doc: dict):
        data = self._load_data()
        vector_doc["_id"] = str(len(data["vectors"]) + 1)
        data["vectors"].append(vector_doc)
        self._save_data(data)
        return vector_doc

    def get_vectors(self, user_id: str):
        data = self._load_data()
        return [v for v in data["vectors"] if v["user_id"] == user_id]

    # ----------------- Conversation Methods -----------------
    def create_conversation(self, conv: dict):
        data = self._load_data()
        conv["_id"] = str(len(data["conversations"]) + 1)
        data["conversations"].append(conv)
        self._save_data(data)
        return conv

    def get_conversations(self, user_id: str):
        data = self._load_data()
        return [c for c in data["conversations"] if c["user_id"] == user_id]

# --------- Singleton instance ---------
json_storage = JSONStorage()
