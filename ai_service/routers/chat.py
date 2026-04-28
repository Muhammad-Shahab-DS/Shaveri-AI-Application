from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import List, Optional
from ai_service.services.rag_engine import process_chat
from ai_service.services.vector_store import get_db
from bson import ObjectId

router = APIRouter(prefix="/ai", tags=["AI Chat"])


class ChatRequest(BaseModel):
    agent_id: str
    tenant_id: str
    message: str
    conversation_history: List[dict] = []
    channel: str = "widget"
    tenant_api_keys: Optional[dict] = None


@router.post("/chat")
async def ai_chat(data: ChatRequest):
    db = get_db()

    # Load agent config
    agent = await db.agents.find_one({"_id": ObjectId(data.agent_id)})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    # Load tenant info for business context
    tenant = await db.tenants.find_one({"_id": ObjectId(data.tenant_id)})
    if tenant:
        agent["business_name"] = tenant.get("business_name", "")
        agent["business_type"] = tenant.get("business_type", "")

    result = await process_chat(
        agent=agent,
        message=data.message,
        conversation_history=data.conversation_history,
        tenant_api_keys=data.tenant_api_keys or {},
    )

    return result
