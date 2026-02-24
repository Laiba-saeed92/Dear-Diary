from fastapi import APIRouter, HTTPException
from datetime import datetime
from bson import ObjectId
from app.services import oauth_service, user_service

from app.schemas.auth_schema import (
    GoogleAuthRequest,
    TokenResponse
)
from app.services.oauth_service import (
    verify_google_token
)
from app.utils.jwt_handler import create_access_token
from app.db.database import user_collection

router = APIRouter()

@router.post("/google", response_model=TokenResponse)
async def google_auth(payload: GoogleAuthRequest):

    idinfo = verify_google_token(payload.id_token)

    if not idinfo:
        raise HTTPException(status_code=400, detail="Invalid Google token")

    user = await user_service.social_signup_or_login(
        email=idinfo["email"],
        first_name=idinfo.get("given_name"),
        last_name=idinfo.get("family_name"),
        provider="google",
        provider_id=idinfo["sub"],
        fcmToken=payload.fcmToken,
    )

    return user  # already has access_token & token_type
