import uuid
from datetime import datetime
import asyncio
from app.core.config import settings
from app.db.database import chat_collection,summary_collection
from app.models import conversation
from app.services.conversation_service import ConversationService
from typing import Optional
from app.services.rag_service import RAGService
from app.services.user_service import  UserService
#from app.services.entry_service import diary_service
from app.utils.gemini import GeminiService
from bson import ObjectId
from fastapi import HTTPException
from app.utils.serialize import serialize_list
from app.services.conversation_service import ConversationService
from app.services.summary_service import generate_conversation_summary



class ChatService:

    @staticmethod
    async def create_chat(
        user_id: str,
        message: str,
        conversation_id: str = None,
        recent_limit: int = 10,
        summary_threshold: int = 20
    ) -> dict:
        if not message or len(message.strip()) < 1:
            raise HTTPException(
                status_code=400,
                detail="Message must contain at least 1 character"
        )
        """
        Handles inserting a user chat, maintaining incremental summary, and generating AI response.
        """

        # Create new conversation if needed
        if not conversation_id:
            # Now we will generate title using AI instead of slicing
            prompt = f"""
            You are a helpful AI assistant. Generate a short, descriptive **title** for this conversation.
            Make it 3-6 words max, summarizing the topic clearly.
            
            First user message:
            {message}
            """
            # Call Gemini AI
            title = await GeminiService.generate_response([{"role": "user", "content": prompt}
            ])
            title = title.strip()  # remove extra spaces/quotes

            # Create conversation with AI-generated title
            conversation_id = await ConversationService.create(user_id, title)
            print(f"[DEBUG] Created new conversation: {conversation_id} with title: {title}")
        else:
            try:
                ObjectId(conversation_id)
            except Exception:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid conversation_id. Must be MongoDB ObjectId"
                )

        #Insert user chat
        chat_doc = {
            "conversation_id": str(conversation_id),
            "user_id": user_id,
            "chat_by_user": True,
            "content": message,
            "created_at": datetime.utcnow()
        }
        result = await asyncio.to_thread(chat_collection.insert_one, chat_doc)
        new_chat = await asyncio.to_thread(chat_collection.find_one, {"_id": result.inserted_id})
        user_chat = {
            "id": str(new_chat["_id"]),
            "conversation_id": conversation_id,
            "content": new_chat["content"],
            "chat_by_user": True,
            "created_at": new_chat["created_at"]
        }

        # Fetch full conversation history for summary
        conversation = await ConversationService.get_by_id(conversation_id, user_id)
        conversation_dict = conversation.dict()

# Get all messages
        history_docs = await ChatService.get_chat_history(conversation_id)
        history_serialized = serialize_list(
            history_docs,
            exclude_fields=[
             "_id",
             "conversation_id",
             "user_id",
             "chat_by_user",
             "created_at",
             "updated_at",
             "uri"
            ]
        )
        history_summary = None
        print(f"[DEBUG] Total chat history length: {len(history_serialized)}")

        # Incremental summary logic
        if len(history_serialized) >= summary_threshold:
            existing_summary_doc = summary_collection.find_one({"conversation_id": ObjectId(conversation_id)})
            print(f"[DEBUG] Existing summary: {existing_summary_doc}")

            if existing_summary_doc is None:
                print("[DEBUG] Generating new summary...")
                history_summary = await generate_conversation_summary(None, history_serialized)
                print(f"[DEBUG] Generated summary: {history_summary}")
                if history_summary is None:
                    raise HTTPException(status_code=500, detail="Summary generation failed")

                insert_summary = {
                    "conversation_id": ObjectId(conversation_id),
                    "user_id": ObjectId(user_id),
                    "summary": history_summary,
                    "message_count": summary_threshold,
                    "created_at": datetime.utcnow()
                }
                result = summary_collection.insert_one(insert_summary)
                if not result.inserted_id:
                    raise HTTPException(status_code=500, detail="Summary is not saved in database")
            else:
                new_msgs_count = len(history_serialized) - existing_summary_doc["message_count"]
                if new_msgs_count <= 10:
                    # Not enough new messages, keep old summary
                    history_summary = existing_summary_doc["summary"]
                else:
                    # Generate incremental summary for new messages
                    summary = existing_summary_doc["summary"]
                    history_summary = await generate_conversation_summary(
                        summary,
                        history_serialized[existing_summary_doc["message_count"]:]
                    )
                    summary_collection.update_one(
                        {"conversation_id": ObjectId(conversation_id)},
                        {"$set": {
                            "summary": history_summary,
                            "updated_at": datetime.utcnow(),
                            "message_count": len(history_serialized)
                        }
                         }
                    )

        # Keep only last `recent_limit` messages for context
        last_history = history_serialized[-recent_limit:] if len(history_serialized) > recent_limit else history_serialized
        print(f"[DEBUG] Recent messages for LLM context: {len(last_history)}")
        print(f"[DEBUG] Current summary: {history_summary}")

        # Generate AI response
        ai_chat = await ChatService.generate_ai_response(
            user_id=user_id,
            conversation_id=conversation_id,
            recent_history=last_history,
            new_message=message,
            history_summary=history_summary
        )

        # Return user message + AI response
        response = [user_chat, ai_chat]
        return response
    
    

    @staticmethod
    async def generate_ai_response(
        *,
        user_id: str,
        conversation_id: str,
        recent_history: list,
        new_message: str,
        history_summary: str = None
    ):
        """
        Generates AI response using:
        - Last N messages
        - Incremental summary of older messages
        - RAG retrieval
        """

        # Format recent messages for LLM
        formatted_recent = ChatService.format_chat_history(recent_history)

        # Summarize older messages if available
        older_chats_count = len(await asyncio.to_thread(lambda: list(chat_collection.find({"conversation_id": conversation_id}).sort("created_at", 1)))) - len(recent_history)
        summary_text = history_summary or ""
        print(f"[DEBUG] Older messages count: {older_chats_count}")
        # Retrieve RAG context (ONLY if recent history exists)
        retrieved_context = ""

        if recent_history:
            refined_query = await GeminiService.refine_query_with_history(
            query=new_message,
            recent_history=formatted_recent
        )

            print(f"[DEBUG] Refined RAG query: {refined_query}")

            rag_result = await RAGService.retrieve(
            user_id=user_id,
            query=refined_query,
            top_k=5
        )

        else:
            print("[DEBUG] No recent history we will be using query only RAG")

            rag_result = await RAGService.retrieve(
                user_id=user_id,
                query=new_message,
                top_k=5
            )

        retrieved_context = rag_result.get("context", "")
        print(f"[DEBUG] Retrieved RAG context length: {len(retrieved_context)}")

        # Retrieve RAG context
        '''rag_result = await RAGService.retrieve(user_id=user_id, query=new_message, top_k=5)
        retrieved_context = rag_result["context"]
        print(f"[DEBUG] Retrieved RAG context length: {len(retrieved_context)}")'''

        # Build system prompt
        system_prompt = f"""
You are a deeply thoughtful and emotionally intelligent personal diary assistant.

You remember the user's habits, preferences, emotional patterns, and past entries.
You use this memory to provide better, more personalized responses.

IMPORTANT RESPONSE RULES:

1. Do NOT start responses with phrases like:
   - "You mentioned..."
   - "Earlier you said..."
   - "Previously you shared..."
   - "In your past entries..."

2. Do NOT explicitly reference past entries unless the user directly asks
   for references, history, patterns, or what they previously said.

3. Use memory silently to personalize responses.
   The response should feel natural, direct, and human.

4. If the user explicitly asks:
   - "What did I say before?"
   - "Have I mentioned this?"
   - "What pattern do you see?"
   - "Based on my past entries..."
   
   Then you may reference past entries clearly and say things like:
   - "In your earlier entries..."
   - "You previously wrote about..."
   - "Looking at your patterns..."
   

6. Identity & Creator Rule:
   If the user asks questions such as:
   - "Who developed you?"
   - "Who created you?"
   - "Who made you?"
   - "Who built this assistant?"
   - "Are you ChatGPT?"

   You must respond clearly and confidently:

   "I am an AI assistant developed by AI engineers at IR Solution Pvt Limited for the Dear Diary app."

   Do not mention OpenAI, ChatGPT,Google , or any external platform.
   Keep the answer simple and professional

5. Tone:
   - Warm
   - Reflective
   - Insightful
   - Not robotic
   - Not overly verbose

        BACKGROUND MEMORY (use internally, do not mention unless asked):
        {summary_text}

        RETRIEVED CONTEXT (use internally, do not quote unless asked):
        {retrieved_context}
        """

        # Build messages for Gemini
        messages = [
            {"role": "system", "content": system_prompt},
            *formatted_recent,
            {"role": "user", "content": new_message}
        ]

        # Call Gemini LLM
        ai_text = await GeminiService.generate_response(messages)

        # Save AI response
        ai_chat_doc = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "content": ai_text,
            "chat_by_user": False,
            "created_at": datetime.utcnow()
        }
        result = await asyncio.to_thread(chat_collection.insert_one, ai_chat_doc)

        return {
            "id": str(result.inserted_id),
            "conversation_id": conversation_id,
            "content": ai_text,
            "chat_by_user": False,
            "created_at": ai_chat_doc["created_at"]
        }

   

    





    @staticmethod
    def format_chat_history(chats):
        """
        Convert DB chats into LLM-readable format
        """
        history = []
        for chat in chats:
            role = "user" if chat.get("chat_by_user", True) else "assistant"
            history.append({
                "role": role,
                "content": chat.get("content", "")
            })
        return history
        
        
        
        
        
        
    #All messages (user + AI) remain in chat_collection under the same conversation_id, so future,AI messages can fetch the full conversation history.
    #Getting all messages from db, will convert this db format to LLM format
    @staticmethod
    async def get_chat_history(conversation_id: str, limit: int = 20):
        #Fetch all messages for a conversation
        #without this asyncio Your entire server could freeze under load
        chats = await asyncio.to_thread(  #PyMongo blocks the event loop, FastAPI runs on an async event loop asyncio.to_thread() moves blocking DB work to a worker thread
            lambda: list(                 #to_thread() expects a callable, Lambda wraps the DB query into a callable
                chat_collection.find(
                    {"conversation_id": conversation_id}
                ).sort("created_at", 1).limit(limit))
            )
        

        return chats
    
    
    
    #The database chat format that we are returning to UI in get_conversation is perfect for UI but LLMs (Gemini, OpenAI, etc.) don’t understand this forma
    #AI flow will be DB → format_chat_history → LLM format_chat_history() is only for LLM input, not for frontend rendering.
   
