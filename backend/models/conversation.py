from pydantic import BaseModel, Field
from typing import Optional, List


class ChatMessage(BaseModel):
    role: str
    content: str
    detected_language: Optional[str] = None
    model_used: Optional[str] = None
    tokens_used: int = 0
    credits_deducted: int = 0
    timestamp: Optional[str] = None


class WidgetChatRequest(BaseModel):
    widget_id: str
    session_id: str
    message: str = Field(..., min_length=1, max_length=2000)


class WidgetChatResponse(BaseModel):
    response: str
    conversation_id: str
    session_id: str


class ConversationResponse(BaseModel):
    id: str
    tenant_id: str
    agent_id: str
    channel: str
    customer_id: str
    customer_name: Optional[str] = None
    status: str
    messages: List[dict]
    total_messages: int
    total_tokens: int = 0
    total_credits_used: int = 0
    started_at: Optional[str] = None
    last_message_at: Optional[str] = None
