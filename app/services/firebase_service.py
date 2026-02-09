import firebase_admin    #pip install firebase-admin
from firebase_admin import credentials, messaging
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
cred_path = BASE_DIR / "firebase_service_account.json"

if not firebase_admin._apps:
    cred = credentials.Certificate(str(cred_path))
    firebase_admin.initialize_app(cred)


def send_push_notification(token: str, title: str, body: str, data: dict | None = None):
    message = messaging.Message(
        notification=messaging.Notification(
            title=title,
            body=body
        ), 
        token=token,
        data=data or {}
    )
    return messaging.send(message)
