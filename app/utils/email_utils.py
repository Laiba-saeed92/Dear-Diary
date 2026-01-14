'''from fastapi_mail import FastMail, MessageSchema
from app.core.config import conf
fm = FastMail(conf)

async def send_account_email(background_tasks, to_email: str, subject: str, body: str):
    """
    Sends an email asynchronously using FastMail + BackgroundTasks.
    """
    message = MessageSchema(
        subject=subject,
        recipients=[to_email],
        body=body,
        subtype="plain"
    )
    background_tasks.add_task(fm.send_message, message)'''