from fastapi import APIRouter, HTTPException, Request
from backend.models.conversation import WidgetChatRequest, WidgetChatResponse
from backend.services.agent_service import AgentService
from backend.services.ai_service import ai_client
from backend.database import get_database
from backend.utils.helpers import utc_now, objectid_to_str
from backend.middleware.rate_limit_middleware import limiter
from bson import ObjectId

router = APIRouter(prefix="/api/chat", tags=["Chat"])

# Model pricing per 1M tokens (USD)
MODEL_PRICING = {
    "gemini-2.0-flash":        {"input": 0.10,  "output": 0.40},
    "gemini-1.5-pro":          {"input": 1.25,  "output": 5.00},
    "gpt-4o-mini":             {"input": 0.15,  "output": 0.60},
    "gpt-4o":                  {"input": 2.50,  "output": 10.00},
    "llama-3.3-70b-versatile": {"input": 0.59,  "output": 0.79},
    "llama-3.1-8b-instant":    {"input": 0.05,  "output": 0.08},
    "llama-3.3-70b-specdec":   {"input": 0.59,  "output": 0.99},
    "gemma2-9b-it":            {"input": 0.20,  "output": 0.20},
    "mixtral-8x7b-32768":      {"input": 0.24,  "output": 0.24},
}


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Estimate USD cost based on model and token counts."""
    pricing = MODEL_PRICING.get(model, {"input": 0.10, "output": 0.40})
    input_cost = (input_tokens / 1_000_000) * pricing["input"]
    output_cost = (output_tokens / 1_000_000) * pricing["output"]
    return round(input_cost + output_cost, 6)


@router.post("/widget")
@limiter.limit("20/hour")
async def widget_chat(request: Request, data: WidgetChatRequest):
    # Find agent by widget_id
    agent = await AgentService.get_agent_by_widget_id(data.widget_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Widget not found")

    if agent.get("status") != "active":
        raise HTTPException(status_code=403, detail="Agent is not active")

    # Check domain whitelist
    widget_config = agent.get("channels", {}).get("widget", {})
    allowed_domains = widget_config.get("allowed_domains", [])
    origin = request.headers.get("origin", "")
    if allowed_domains:
        origin_host = origin.replace("https://", "").replace("http://", "").split("/")[0]
        if origin_host and origin_host not in allowed_domains:
            raise HTTPException(status_code=403, detail="Domain not allowed")

    tenant_id = agent["tenant_id"]
    agent_id = agent["_id"]
    db = get_database()
    now = utc_now()

    # Check subscription conversation limit
    from datetime import timezone
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    tenant = await db.tenants.find_one({"_id": ObjectId(tenant_id)}, {"subscription": 1})
    limits = (tenant or {}).get("subscription", {}).get("limits", {})
    max_convos = limits.get("max_conversations_per_month", 100)
    if max_convos > 0:  # -1 = unlimited
        current_count = await db.conversations.count_documents({
            "tenant_id": ObjectId(tenant_id),
            "started_at": {"$gte": month_start},
        })
        if current_count >= max_convos:
            raise HTTPException(status_code=429, detail="Monthly conversation limit reached")

    # Get or create conversation
    conversation = await db.conversations.find_one({
        "agent_id": ObjectId(agent_id),
        "customer_id": data.session_id,
        "channel": "widget",
        "status": "active",
    })

    if not conversation:
        conversation = {
            "tenant_id": ObjectId(tenant_id),
            "agent_id": ObjectId(agent_id),
            "channel": "widget",
            "customer_id": data.session_id,
            "customer_name": None,
            "status": "active",
            "is_human_takeover": False,
            "messages": [],
            "total_messages": 0,
            "total_tokens": 0,
            "started_at": now,
            "last_message_at": now,
        }
        result = await db.conversations.insert_one(conversation)
        conversation["_id"] = result.inserted_id

    # Build conversation history (last 5 turns)
    recent_messages = conversation.get("messages", [])[-10:]
    history = [{"role": m["role"], "content": m["content"]} for m in recent_messages]

    # Call AI service (BYOK - tenant keys are fetched by ai_client)
    try:
        ai_response = await ai_client.chat(
            agent_id=agent_id,
            tenant_id=tenant_id,
            message=data.message,
            conversation_history=history,
            channel="widget",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail="AI service unavailable")

    response_text = ai_response.get("reply", "Sorry, I could not process your request.")
    tokens_used = ai_response.get("tokens_used", 0)
    input_tokens = ai_response.get("input_tokens", 0)
    output_tokens = ai_response.get("output_tokens", 0)
    model_used = ai_response.get("model_used", "")

    # Add messages to conversation
    user_msg = {
        "role": "user",
        "content": data.message,
        "detected_language": ai_response.get("detected_language"),
        "timestamp": now.isoformat(),
        "tokens_used": 0,
    }
    assistant_msg = {
        "role": "assistant",
        "content": response_text,
        "model_used": model_used,
        "tokens_used": tokens_used,
        "timestamp": now.isoformat(),
    }

    await db.conversations.update_one(
        {"_id": conversation["_id"]},
        {
            "$push": {"messages": {"$each": [user_msg, assistant_msg]}},
            "$inc": {
                "total_messages": 2,
                "total_tokens": tokens_used,
            },
            "$set": {"last_message_at": now},
        },
    )

    # Log usage (replaces credit deduction)
    estimated_cost = estimate_cost(model_used, input_tokens, output_tokens)
    await db.usage_logs.insert_one({
        "tenant_id": ObjectId(tenant_id),
        "agent_id": ObjectId(agent_id),
        "conversation_id": conversation["_id"],
        "channel": "widget",
        "model_used": model_used,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": tokens_used,
        "estimated_cost_usd": estimated_cost,
        "created_at": now,
    })

    return {
        "success": True,
        "data": {
            "response": response_text,
            "conversation_id": str(conversation["_id"]),
            "session_id": data.session_id,
        },
    }
