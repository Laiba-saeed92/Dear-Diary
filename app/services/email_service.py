#app/services/email_service.py
#EmailService decides how to send it.

import smtplib
from email.message import EmailMessage
from app.core.config import settings


class EmailService:
    """
    Handles all outgoing emails
    """

    async def send_verification_code(self, email: str, code: str) -> None:
        """
        Sends an email verification code to the user
        """

        message = EmailMessage()
        message["Subject"] = "Verify Your Email"
        message["From"] = settings.FROM_EMAIL
        message["To"] = email

        message.set_content(
            f"""
Hello,

You requested to verify your email address.

Your verification code is:

{code}

This code is valid for 10 minutes.

If you did not request this, please ignore this email.

Regards,
Dear Diary Team
"""
        )

        try:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(
                    settings.SMTP_USERNAME,
                    settings.SMTP_PASSWORD
                )
                server.send_message(message)

        except Exception as e:
            # Log this in real apps
            raise RuntimeError("Failed to send verification email") from e


email_service = EmailService()
