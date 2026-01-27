from app.db.database import chat_collection, conversation_collection

def cleanup_legacy_conversations():
    chats = chat_collection.delete_many(
        {"conversation_id": {"$regex": "^conv_"}}
    )

    convos = conversation_collection.delete_many(
        {"_id": {"$type": "string"}}
    )

    print(f"Deleted chats: {chats.deleted_count}")
    print(f"Deleted conversations: {convos.deleted_count}")

if __name__ == "__main__":
    cleanup_legacy_conversations()
