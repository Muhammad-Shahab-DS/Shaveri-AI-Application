import asyncio
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from backend.config import settings


class EmailService:
    @staticmethod
    def _send_sync(to: str, subject: str, html_body: str) -> bool:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{settings.FROM_NAME} <{settings.FROM_EMAIL}>"
        msg["To"] = to

        html_part = MIMEText(html_body, "html")
        msg.attach(html_part)

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.FROM_EMAIL, to, msg.as_string())
        return True

    @staticmethod
    async def send_email(to: str, subject: str, html_body: str):
        try:
            return await asyncio.to_thread(EmailService._send_sync, to, subject, html_body)
        except Exception as e:
            print(f"Email send failed: {e}")
            return False

    @staticmethod
    async def send_welcome_email(to: str, business_name: str):
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2>Welcome to Shaveri AI!</h2>
            <p>Assalam o Alaikum,</p>
            <p>Thank you for registering <strong>{business_name}</strong> on Shaveri AI.</p>
            <p>You can now:</p>
            <ul>
                <li>Create your AI agent</li>
                <li>Add your business data</li>
                <li>Connect WhatsApp, Instagram, or Website Widget</li>
            </ul>
            <p>Get started at <a href="{settings.BASE_URL}">Shaveri AI Dashboard</a></p>
            <p>Best regards,<br>Shaveri AI Team</p>
        </body>
        </html>
        """
        return await EmailService.send_email(to, "Welcome to Shaveri AI!", html)

    @staticmethod
    async def send_password_reset_email(to: str, reset_token: str):
        reset_url = f"{settings.BASE_URL}/reset-password.html?token={reset_token}"
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2>Password Reset Request</h2>
            <p>Click the link below to reset your password:</p>
            <p><a href="{reset_url}">Reset Password</a></p>
            <p>This link expires in 1 hour.</p>
            <p>If you didn't request this, please ignore this email.</p>
        </body>
        </html>
        """
        return await EmailService.send_email(to, "Password Reset - Shaveri AI", html)


email_service = EmailService()
