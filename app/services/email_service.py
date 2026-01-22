#app/services/email_service.py
#EmailService decides how to send it.

import smtplib
from email.message import EmailMessage
from app.core.config import settings


class EmailService:
    """ Handles all outgoing emails
    """
    async def send_verification_code(self, email: str, code: str) -> None:
        """
        Sends an email verification code to the user
        """
        print("uper kuch bhi")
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
This code is valid for 60 seconds.
If you did not request this, please ignore this email.
Regards,
Dear Diary Team
"""
        )

        try:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server: # SMTP is the standard protocol used to send emails over the internet
                server.starttls() #SMTP is how your backend talks to an email server,It is the “post office” that delivers your emails
                server.login(
                    settings.SMTP_USERNAME,
                    settings.SMTP_PASSWORD
                )
                server.send_message(message)
                print('neechy kuch bhi')

        except Exception as e:
            # Log this in real apps
            raise RuntimeError("Failed to send verification email") from e
    async def send_password_reset_code(self, email: str, code: str) -> None:
        """
        Used for: Forgot password 
        """
        
        message = EmailMessage()
        message["Subject"] = "Reset Your Password"
        message["From"] = settings.FROM_EMAIL
        message["To"] = email

        message.set_content(
            f"""
Hello,

We received a request to reset your password.

Your password reset code is:
{code}
This code is valid for 60 seconds.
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
                print("neechy wala kuch bhi")
        except Exception as e:
            raise RuntimeError("Failed to send password reset email") from e
    
        


email_service = EmailService()
