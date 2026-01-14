import smtplib
from email.message import EmailMessage

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USERNAME = "21pwcse1985@uetpeshawar.edu.pk"
SMTP_PASSWORD = "qyckqzwlrlsmvspx"  # 16-char App Password
FROM_EMAIL = SMTP_USERNAME
TO_EMAIL = SMTP_USERNAME  # send to yourself

msg = EmailMessage()
msg["From"] = FROM_EMAIL
msg["To"] = TO_EMAIL
msg["Subject"] = "Test Email from Python"
msg.set_content("This is a test email to verify SMTP setup.")

try:
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(msg)
    print("✅ Email sent successfully!")
except Exception as e:
    print("❌ Failed to send email:", e)
