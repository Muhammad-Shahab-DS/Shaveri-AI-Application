from pydantic import BaseModel, Field
from typing import Optional, List


class PersonaConfig(BaseModel):
    name: str = "AI Assistant"
    greeting: str = "Hello! How can I help you today?"
    tone: str = "friendly"
    fallback_message: str = "I'm not sure about that. Could you please rephrase?"


class AIConfig(BaseModel):
    model_provider: str = "gemini"
    model_name: str = "gemini-1.5-flash"
    temperature: float = Field(default=0.7, ge=0.0, le=1.0)
    max_tokens: int = Field(default=500, ge=100, le=4096)
    system_prompt_override: Optional[str] = None


class WidgetConfig(BaseModel):
    enabled: bool = False
    style: str = "bubble"
    theme_color: str = "#10B981"
    position: str = "bottom-right"
    bubble_text: str = "Chat with us!"
    header_text: str = "Support"
    greeting_delay: int = 0
    allowed_domains: List[str] = []


class WhatsAppConfig(BaseModel):
    enabled: bool = False
    phone_number_id: Optional[str] = None
    waba_id: Optional[str] = None
    access_token_encrypted: Optional[str] = None
    webhook_verified: bool = False


class InstagramConfig(BaseModel):
    enabled: bool = False
    ig_account_id: Optional[str] = None
    page_id: Optional[str] = None
    access_token_encrypted: Optional[str] = None


class ChannelsConfig(BaseModel):
    widget: WidgetConfig = WidgetConfig()
    whatsapp: WhatsAppConfig = WhatsAppConfig()
    instagram: InstagramConfig = InstagramConfig()


# --- Request Models ---

class CreateAgentRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    business_type: Optional[str] = None
    icon: str = "bot"
    language_mode: str = "auto"
    persona: PersonaConfig = PersonaConfig()
    ai_config: AIConfig = AIConfig()


class UpdateAgentRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    language_mode: Optional[str] = None
    persona: Optional[PersonaConfig] = None
    ai_config: Optional[AIConfig] = None
    channels: Optional[ChannelsConfig] = None


class AgentStatusRequest(BaseModel):
    status: str = Field(..., pattern="^(active|inactive)$")


class TestAgentRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_history: Optional[list] = []


# --- Response Models ---

class AgentResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    description: Optional[str] = None
    icon: str = "bot"
    status: str = "active"
    language_mode: str = "auto"
    persona: dict
    ai_config: dict
    knowledge_base: Optional[dict] = None
    channels: Optional[dict] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
