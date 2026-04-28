import httpx
from backend.config import settings
from backend.database import get_database
from bson import ObjectId


class AIServiceClient:
    """HTTP client for communicating with the internal AI microservice.
    Supports BYOK (Bring Your Own Keys) by passing tenant API keys."""

    def __init__(self):
        self.base_url = settings.AI_SERVICE_URL
        self.secret = settings.AI_SERVICE_SECRET

    async def _get_tenant_keys(self, tenant_id: str) -> dict:
        """Retrieve and decrypt tenant API keys from database."""
        db = get_database()
        tenant = await db.tenants.find_one(
            {"_id": ObjectId(tenant_id)},
            {"api_keys": 1},
        )
        if not tenant:
            return {}

        raw_keys = tenant.get("api_keys", {})

        # Decrypt keys if encryption is configured
        from backend.routers.settings import decrypt_key
        return {
            "gemini_key": decrypt_key(raw_keys.get("gemini_key")) or "",
            "openai_key": decrypt_key(raw_keys.get("openai_key")) or "",
            "groq_key": decrypt_key(raw_keys.get("groq_key")) or "",
        }

    async def chat(self, agent_id: str, tenant_id: str, message: str,
                   conversation_history: list, channel: str) -> dict:
        tenant_keys = await self._get_tenant_keys(tenant_id)

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/ai/chat",
                json={
                    "agent_id": agent_id,
                    "tenant_id": tenant_id,
                    "message": message,
                    "conversation_history": conversation_history,
                    "channel": channel,
                    "tenant_api_keys": tenant_keys,
                },
                headers={"X-Service-Secret": self.secret},
            )
            response.raise_for_status()
            return response.json()

    async def embed(self, texts: list, agent_id: str, tenant_id: str) -> dict:
        tenant_keys = await self._get_tenant_keys(tenant_id)

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/ai/embed",
                json={
                    "texts": texts,
                    "agent_id": agent_id,
                    "tenant_id": tenant_id,
                    "tenant_api_keys": tenant_keys,
                },
                headers={"X-Service-Secret": self.secret},
            )
            response.raise_for_status()
            return response.json()

    async def scrape_web(self, url: str, scrape_type: str, options: dict = None) -> dict:
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{self.base_url}/ai/scrape/web",
                json={
                    "url": url,
                    "scrape_type": scrape_type,
                    "options": options or {},
                },
                headers={"X-Service-Secret": self.secret},
            )
            response.raise_for_status()
            return response.json()

    async def parse_file(self, file_path: str, file_type: str) -> dict:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/ai/parse/file",
                json={
                    "file_path": file_path,
                    "file_type": file_type,
                },
                headers={"X-Service-Secret": self.secret},
            )
            response.raise_for_status()
            return response.json()


ai_client = AIServiceClient()
