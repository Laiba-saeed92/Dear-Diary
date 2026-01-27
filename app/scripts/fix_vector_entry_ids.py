# scripts/fix_vector_entry_ids.py

import asyncio
from bson import ObjectId
from app.db.database import vector_collection
import ast

async def fix_entry_ids():
    vectors = await asyncio.to_thread(lambda: list(vector_collection.find({})))

    for v in vectors:
        old_entry = v.get("entry_id")

        # If entry_id is a dict
        if isinstance(old_entry, dict):
            entry_id = str(old_entry.get("_id") or old_entry.get("id"))
            await asyncio.to_thread(
                vector_collection.update_one,
                {"_id": v["_id"]},
                {"$set": {"entry_id": entry_id}}
            )
            print("Updated vector:", v["_id"])

        # If entry_id is a string of dict
        elif isinstance(old_entry, str) and old_entry.startswith("{"):
            try:
                old_entry_dict = ast.literal_eval(old_entry)
                entry_id = str(old_entry_dict.get("_id") or old_entry_dict.get("id"))
                await asyncio.to_thread(
                    vector_collection.update_one,
                    {"_id": v["_id"]},
                    {"$set": {"entry_id": entry_id}}
                )
                print("Updated vector:", v["_id"])
            except Exception as e:
                print("Skipping vector", v["_id"], "error:", e)

    print("All vectors updated!")

if __name__ == "__main__":
    asyncio.run(fix_entry_ids())
