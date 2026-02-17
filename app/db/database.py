from pymongo import MongoClient
from pymongo.server_api import ServerApi
from app.core.config import settings


if settings.USE_MONGODB:
    mongo_uri = (
        settings.MONGODB_URI_PROD
        if settings.USE_PROD_DB
        else settings.MONGODB_URI_DEV
    )

    client = MongoClient(
    mongo_uri,
    server_api=ServerApi("1") ) # ensures modern server API
    # Database Selection
    if settings.USE_PROD_DB:
        db = client["deardiary"]
    else:
        db = client["deardiary_dev"]
else:
    db = None

# Database Selection


entry_collection = db["entries"]
user_collection = db["users"]
insights_collection = db["insights"]
#voice_collection = db["voices"]
conversation_collection= db["conversations"]
chat_collection= db["chat_messages"]
vector_collection= db["vectors"]
notification_collection= db["notifications"]
summary_collection= db["summary"]
print(db.list_collection_names()) 
