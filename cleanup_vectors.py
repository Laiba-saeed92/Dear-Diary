from app.db.database import vector_collection

if __name__ == "__main__":
    user_id = "696aa8ce1a5a691923297bd6"  # put real user id

    result = vector_collection.delete_many({"user_id": user_id})
    print(f"Deleted {result.deleted_count} vectors for user {user_id}")