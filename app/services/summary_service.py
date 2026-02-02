# app/services/summary_service.py

from app.utils.gemini import GeminiService

def generate_conversation_summary(existing_summary: str | None, messages: list) -> str:
    """
    Generates a new or incremental summary.
    - If existing_summary is None → summarize all messages
    - Else → extend the existing summary with new messages
    """

    conversation_text = "\n".join(
        [f"{m.get('role', 'user')}: {m.get('content', '')}" for m in messages]
    )

    if existing_summary:
        prompt = [
            {"role": "system", "content": "You summarize conversations incrementally."},
            {
                "role": "user",
                "content": f"""
Existing summary:
{existing_summary}

New messages:
{conversation_text}

Update the summary concisely without repeating.
"""
            }
        ]
    else:
        prompt = [
            {"role": "system", "content": "You summarize conversations."},
            {
                "role": "user",
                "content": f"Summarize the following conversation:\n{conversation_text}"
            }
        ]

    return GeminiService.generate_response(prompt)
