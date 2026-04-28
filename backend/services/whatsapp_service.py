import httpx
import hmac
import hashlib
from backend.config import settings


class WhatsAppService:
    def __init__(self):
        self.api_version = settings.META_API_VERSION
        self.app_secret = settings.META_APP_SECRET

    async def send_message(self, phone_number_id: str, access_token: str,
                           to: str, text: str) -> dict:
        url = f"https://graph.facebook.com/{self.api_version}/{phone_number_id}/messages"
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": text},
        }
        headers = {"Authorization": f"Bearer {access_token}"}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            return response.json()

    async def verify_credentials(self, phone_number_id: str, access_token: str) -> bool:
        url = f"https://graph.facebook.com/{self.api_version}/{phone_number_id}"
        headers = {"Authorization": f"Bearer {access_token}"}

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(url, headers=headers)
                return response.status_code == 200
        except Exception:
            return False

    def verify_signature(self, payload: bytes, signature: str) -> bool:
        if not self.app_secret or not signature:
            return False
        expected = hmac.new(
            self.app_secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(f"sha256={expected}", signature)


whatsapp_service = WhatsAppService()
