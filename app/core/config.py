# app/core/config.py
from typing import Optional, List
from pydantic import Field
from  pydantic_settings import BaseSettings 

try:
    from fastapi_mail import ConnectionConfig
except Exception as e:
    print("unable to import fastapi mail")

class Settings(BaseSettings):
    PROJECT_NAME: str = "Dear Diary"
    SECRET_KEY: str = Field(..., alias='SECRET_KEY')  # No default, must be set in .env
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15

    MONGODB_URI_PROD: str = Field(..., alias='MONGODB_URI_PROD')  # No default, must be set in .env
    MONGODB_URI_DEV: str =Field(..., alias='MONGODB_URI_DEV')
    CORS_ORIGINS: list[str] = []
    @property 
    def cors_origins_list(self) -> List[str]:
        if isinstance(self.CORS_ORIGINS, str):
            return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
        return self.CORS_ORIGINS

    GEMINI_API_KEY: Optional[str] = None #Optional is good if Gemini features are not always enabled
    USE_PROD_DB: bool = Field(False, alias="USE_PROD_DB") # Set to True to use MongoDB nd False for JSON storage
    USE_MONGODB: bool = Field(False, alias="USE_MONGODB")
    #JSON_STORAGE_PATH: str = "app/db/json_storage.py"
     #Email / SMTP settings required for EmailService
     ##This field may exist OR may be missing,If it is not set, the default is None, #Pydantic will not crash if .env doesn’t provide it
    class Config:
        env_file = ".env"
        extra = "ignore"  # ignores unknown variables like USE_MONGODB
        
    SMTP_HOST: Optional[str] = None 
    SMTP_PORT: Optional[int] = None 
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    FROM_EMAIL: Optional[str] = None
    


'''conf = ConnectionConfig(

    MAIL_USERNAME="shayanumar277@gmail.com",
    MAIL_PASSWORD="ctaxtfwkyqrsbche",  # use App Password for Gmail
    MAIL_FROM="shayanumar277@gmail.com",
    MAIL_PORT=587,
    MAIL_SERVER="smtp.gmail.com",
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True
)'''
    
settings = Settings() # AS .env = storage raw text ,settings is the Python object that loads and exposes .env values
#app/core/config.py connects Python to .env file because Python cannot read .env by itself.BaseSettings is the bridge




