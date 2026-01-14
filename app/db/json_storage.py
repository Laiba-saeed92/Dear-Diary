import json
from pathlib import Path
from threading import Lock


# Make sure the file path exists
JSON_FILE = Path("entries.json")

# Ensure the file exists
if not JSON_FILE.exists():
    JSON_FILE.write_text("[]", encoding="utf-8")

# Thread-safe lock for file access
lock = Lock()


class JSONStorage:
    def __init__(self):
        # Load existing entries from file or start empty
        if JSON_FILE.exists():
            with open(JSON_FILE, "r", encoding="utf-8") as f:
                try:
                    self.entries = json.load(f)
                except json.JSONDecodeError:
                    self.entries = []
        else:
            self.entries = []

    def save_to_file(self):
        """Save current entries to the JSON file."""
        with lock:
            with open(JSON_FILE, "w", encoding="utf-8") as f:
                json.dump(self.entries, f, indent=2, ensure_ascii=False)

    def create_entry(self, entry_data: dict) -> dict:
        """Add a new entry and return it."""
        self.entries.append(entry_data)
        self.save_to_file()
        return entry_data

    def get_entries_by_user(self, user_id: str) -> list:
        """Return all entries for a user."""
        return [entry for entry in self.entries if entry.get("user_id") == user_id]

    def get_entry(self, entry_id: str) -> dict | None:
        """Return a single entry by ID."""
        for entry in self.entries:
            if entry.get("id") == entry_id:
                return entry
        return None

    def update_entry(self, entry_id: str, update_data: dict) -> dict | None:
        """Update an entry."""
        for entry in self.entries:
            if entry.get("id") == entry_id:
                entry.update(update_data)
                self.save_to_file()
                return entry
        return None

    def delete_entry(self, entry_id: str) -> bool:
        """Delete an entry by ID."""
        for i, entry in enumerate(self.entries):
            if entry.get("id") == entry_id:
                self.entries.pop(i)
                self.save_to_file()
                return True
        return False


# Single instance to import elsewhere
json_storage = JSONStorage()
