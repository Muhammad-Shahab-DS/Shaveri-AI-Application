from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List
from backend.services.agent_service import AgentService
from backend.services.whatsapp_service import whatsapp_service
from backend.services.instagram_service import instagram_service
from backend.dependencies import get_current_tenant
from backend.utils.helpers import success_response
from backend.config import settings

router = APIRouter(prefix="/api/integrations", tags=["Integrations"])


class WhatsAppSetupRequest(BaseModel):
    agent_id: str
    phone_number_id: str
    waba_id: str
    access_token: str


class InstagramSetupRequest(BaseModel):
    agent_id: str
    ig_account_id: str
    page_id: str
    access_token: str


class WidgetConfigRequest(BaseModel):
    agent_id: str
    style: Optional[str] = "bubble"
    theme_color: Optional[str] = "#10B981"
    position: Optional[str] = "bottom-right"
    bubble_text: Optional[str] = "Chat with us!"
    header_text: Optional[str] = None
    greeting_delay: Optional[int] = 0
    allowed_domains: Optional[List[str]] = []


@router.post("/whatsapp/setup")
async def setup_whatsapp(data: WhatsAppSetupRequest,
                         current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(data.agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    # Verify credentials
    valid = await whatsapp_service.verify_credentials(
        data.phone_number_id, data.access_token,
    )
    if not valid:
        raise HTTPException(status_code=400, detail="Invalid WhatsApp credentials")

    # Update agent
    update_data = {
        "channels.whatsapp.enabled": True,
        "channels.whatsapp.phone_number_id": data.phone_number_id,
        "channels.whatsapp.waba_id": data.waba_id,
        "channels.whatsapp.access_token_encrypted": data.access_token,
    }
    agent = await AgentService.update_agent(data.agent_id, current_user["sub"], update_data)

    webhook_url = f"{settings.BASE_URL}/webhooks/whatsapp/{data.agent_id}"
    verify_token = agent.get("channels", {}).get("whatsapp", {}).get("verify_token", "")

    return success_response(data={
        "webhook_url": webhook_url,
        "verify_token": verify_token,
        "message": "WhatsApp connected. Configure the webhook URL in Meta Developer Console.",
    })


@router.post("/instagram/setup")
async def setup_instagram(data: InstagramSetupRequest,
                          current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(data.agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    valid = await instagram_service.verify_credentials(
        data.ig_account_id, data.access_token,
    )
    if not valid:
        raise HTTPException(status_code=400, detail="Invalid Instagram credentials")

    update_data = {
        "channels.instagram.enabled": True,
        "channels.instagram.ig_account_id": data.ig_account_id,
        "channels.instagram.page_id": data.page_id,
        "channels.instagram.access_token_encrypted": data.access_token,
    }
    await AgentService.update_agent(data.agent_id, current_user["sub"], update_data)

    webhook_url = f"{settings.BASE_URL}/webhooks/instagram/{data.agent_id}"

    return success_response(data={
        "webhook_url": webhook_url,
        "message": "Instagram connected. Configure the webhook URL in Meta Developer Console.",
    })


@router.post("/widget/config")
async def configure_widget(data: WidgetConfigRequest,
                           current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(data.agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    update_data = {
        "channels.widget.enabled": True,
        "channels.widget.style": data.style,
        "channels.widget.theme_color": data.theme_color,
        "channels.widget.position": data.position,
        "channels.widget.bubble_text": data.bubble_text,
        "channels.widget.greeting_delay": data.greeting_delay,
        "channels.widget.allowed_domains": data.allowed_domains or [],
    }
    if data.header_text:
        update_data["channels.widget.header_text"] = data.header_text

    agent = await AgentService.update_agent(data.agent_id, current_user["sub"], update_data)

    widget_id = agent.get("channels", {}).get("widget", {}).get("widget_id", "")

    embed_code = f"""<!-- Shaveri AI Chat Widget -->
<script>
  window.ShaveriConfig = {{
    widgetId: "{widget_id}",
    agentId: "{data.agent_id}"
  }};
</script>
<script src="{settings.BASE_URL}/widget/shaveri-widget.js" async></script>"""

    return success_response(data={
        "widget_id": widget_id,
        "embed_code": embed_code,
        "config": agent.get("channels", {}).get("widget", {}),
    })


@router.get("/status/{agent_id}")
async def get_integration_status(agent_id: str,
                                 current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    channels = agent.get("channels", {})
    return success_response(data={
        "whatsapp": {"connected": channels.get("whatsapp", {}).get("enabled", False)},
        "instagram": {"connected": channels.get("instagram", {}).get("enabled", False)},
        "widget": {
            "connected": channels.get("widget", {}).get("enabled", False),
            "widget_id": channels.get("widget", {}).get("widget_id", ""),
        },
    })
