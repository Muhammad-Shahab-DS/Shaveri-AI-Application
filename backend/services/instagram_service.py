import httpx
from backend.config import settings


class InstagramService:
    def __init__(self):
        self.api_version = settings.META_API_VERSION

    async def send_reply(self, page_access_token: str, recipient_id: str, text: str) -> dict:
        url = f"https://graph.facebook.com/{self.api_version}/me/messages"
        payload = {
            "recipient": {"id": recipient_id},
            "message": {"text": text},
        }
        headers = {"Authorization": f"Bearer {page_access_token}"}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            return response.json()

    async def verify_credentials(self, ig_account_id: str, access_token: str) -> bool:
        url = f"https://graph.facebook.com/{self.api_version}/{ig_account_id}"
        headers = {"Authorization": f"Bearer {access_token}"}

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(url, headers=headers)
                return response.status_code == 200
        except Exception:
            return False


instagram_service = InstagramService()
