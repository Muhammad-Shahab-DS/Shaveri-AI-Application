from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
from ai_service.services.gemini_client import GeminiClient

router = APIRouter(prefix="/ai", tags=["AI Embeddings"])


class EmbedRequest(BaseModel):
    texts: List[str]
    agent_id: str
    tenant_id: str
    tenant_api_keys: Optional[dict] = None


@router.post("/embed")
async def embed_texts(data: EmbedRequest):
    keys = data.tenant_api_keys or {}
    gemini_key = keys.get("gemini_key", "")
    if not gemini_key:
        raise ValueError("Gemini API key is required for embeddings. Please add your Gemini key in Settings.")
    client = GeminiClient(api_key=gemini_key)
    embeddings = await client.embed(data.texts)
    return {"embeddings": embeddings}
