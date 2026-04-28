from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse
from backend.services.agent_service import AgentService
from backend.database import get_database

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


# --- WhatsApp Webhooks ---

@router.get("/whatsapp/{agent_id}")
async def whatsapp_verify(agent_id: str, request: Request):
    """Meta webhook verification (GET)."""
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    agent = await AgentService.get_agent_by_id(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    verify_token = agent.get("channels", {}).get("whatsapp", {}).get("verify_token")
    if mode == "subscribe" and token == verify_token:
        return PlainTextResponse(challenge)

    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/whatsapp/{agent_id}")
async def whatsapp_webhook(agent_id: str, request: Request):
    """Handle incoming WhatsApp messages."""
    data = await request.json()

    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            messages = value.get("messages", [])

            for message in messages:
                if message.get("type") == "text":
                    customer_phone = message["from"]
                    text = message["text"]["body"]

                    from backend.tasks.scraping_tasks import process_whatsapp_message
                    process_whatsapp_message.delay(
                        agent_id=agent_id,
                        customer_phone=customer_phone,
                        message=text,
                        message_id=message["id"],
                    )

    return {"status": "ok"}


# --- Instagram Webhooks ---

@router.get("/instagram/{agent_id}")
async def instagram_verify(agent_id: str, request: Request):
    """Meta webhook verification for Instagram."""
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    agent = await AgentService.get_agent_by_id(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    verify_token = agent.get("channels", {}).get("instagram", {}).get("verify_token")
    if mode == "subscribe" and token == verify_token:
        return PlainTextResponse(challenge)

    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/instagram/{agent_id}")
async def instagram_webhook(agent_id: str, request: Request):
    """Handle incoming Instagram DM messages."""
    data = await request.json()

    for entry in data.get("entry", []):
        for messaging in entry.get("messaging", []):
            if "message" in messaging and not messaging["message"].get("is_echo"):
                sender_id = messaging["sender"]["id"]
                text = messaging["message"].get("text", "")

                if text:
                    from backend.tasks.scraping_tasks import process_instagram_message
                    process_instagram_message.delay(
                        agent_id=agent_id,
                        sender_id=sender_id,
                        message=text,
                    )

    return {"status": "ok"}
