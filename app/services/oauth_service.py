from google.oauth2 import id_token
from google.auth.transport import requests
from app.core.config import settings


def verify_google_token(token: str):
    try:
        idinfo = id_token.verify_oauth2_token(
            token,
            requests.Request(),
            settings.GOOGLE_CLIENT_ID
        )
        print("Verified token payload:", idinfo)

        if not idinfo.get("email_verified"):
            return None

        return {
            "email": idinfo["email"],
            "first_name": idinfo.get("given_name"),  # Google uses 'given_name'
            "last_name": idinfo.get("family_name"),  #Google uses 'family_name'
            "provider_id": idinfo["sub"],           # Google uses 'sub'
        }

    except Exception as e:
        print("Verification failed:", e)
        return None