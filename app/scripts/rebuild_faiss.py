import asyncio
import ast
from app.db.database import vector_collection
from app.services.vector_service import VectorService

async def fix_entry_ids():
    print("Fetching all vectors...")
    vectors = await asyncio.to_thread(lambda: list(vector_collection.find({})))
    updated = 0
    user_ids = set()

    for v in vectors:
        old_entry = v.get("entry_id")
        user_ids.add(v.get("user_id"))

        if isinstance(old_entry, dict):
            entry_id = str(old_entry.get("_id") or old_entry.get("id"))
            await asyncio.to_thread(
                vector_collection.update_one,
                {"_id": v["_id"]},
                {"$set": {"entry_id": entry_id}}
            )
            updated += 1
        elif isinstance(old_entry, str) and old_entry.startswith("{"):
            try:
                old_entry_dict = ast.literal_eval(old_entry)
                entry_id = str(old_entry_dict.get("_id") or old_entry_dict.get("id"))
                await asyncio.to_thread(
                    vector_collection.update_one,
                    {"_id": v["_id"]},
                    {"$set": {"entry_id": entry_id}}
                )
                updated += 1
            except Exception as e:
                print("Skipping vector", v["_id"], "error:", e)

    print(f"Finished updating vectors. Total updated: {updated}")
    return user_ids

async def rebuild_faiss_for_users(user_ids):
    print("Rebuilding FAISS indexes for users...")
    for uid in user_ids:
        print(f"Rebuilding FAISS for user {uid}...")
        await VectorService.rebuild_index(uid)
    print("FAISS rebuild complete.")

async def main():
    user_ids = await fix_entry_ids()
    await rebuild_faiss_for_users(user_ids)

if __name__ == "__main__":
    asyncio.run(main())

