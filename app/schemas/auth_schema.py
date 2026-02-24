from pydantic import BaseModel

class GoogleAuthRequest(BaseModel):
    id_token: str
    fcmToken: str | None = None


#class AppleAuthRequest(BaseModel):
    #id_token: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"