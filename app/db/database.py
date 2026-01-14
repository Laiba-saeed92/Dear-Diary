from pymongo import MongoClient
from pymongo.server_api import ServerApi
from app.core.config import settings

client = MongoClient(
    settings.MONGODB_URI,
    server_api=ServerApi("1")
)

db = client["deardiary"]

entry_collection = db["entries"]
user_collection = db["users"]
insights_collection = db["insights"]
voice_collection = db["voices"]
#history_collection = db["history"]
conversation_collection= db["conversations"]
chat_collection= db["chat_messages"]
