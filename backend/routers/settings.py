from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from bson import ObjectId
from cryptography.fernet import Fernet

from backend.dependencies import get_current_tenant
from backend.database import get_database
from backend.config import settings
from backend.services.auth_service import AuthService
from backend.utils.helpers import success_response, utc_now

router = APIRouter(prefix="/api/settings", tags=["Settings"])

# Encryption for API keys
_fernet = Fernet(settings.ENCRYPTION_KEY.encode()) if settings.ENCRYPTION_KEY else None


def encrypt_key(key: str) -> str:
    if not key or not _fernet:
        return key
    return _fernet.encrypt(key.encode()).decode()


def decrypt_key(encrypted: str) -> str:
    if not encrypted or not _fernet:
        return encrypted
    try:
        return _fernet.decrypt(encrypted.encode()).decode()
    except Exception:
        return encrypted


def mask_key(key: str) -> Optional[str]:
    if not key:
        return None
    return "••••••••" + key[-4:]


# ---- Subscription Plans ----

SUBSCRIPTION_PLANS = {
    "free": {
        "name": "Free",
        "price_pkr": 0,
        "max_agents": 1,
        "max_knowledge_items": 10,
        "max_conversations_per_month": 100,
        "channels": ["widget"],
        "features": ["1 AI Agent", "Widget channel only", "10 knowledge items", "100 conversations/month"],
    },
    "pro": {
        "name": "Pro",
        "price_pkr": 2999,
        "max_agents": 5,
        "max_knowledge_items": 100,
        "max_conversations_per_month": 5000,
        "channels": ["widget", "whatsapp", "instagram"],
        "features": ["5 AI Agents", "All channels", "100 knowledge items", "5,000 conversations/month", "Email support"],
    },
    "business": {
        "name": "Business",
        "price_pkr": 7999,
        "max_agents": -1,
        "max_knowledge_items": -1,
        "max_conversations_per_month": -1,
        "channels": ["widget", "whatsapp", "instagram"],
        "features": ["Unlimited Agents", "All channels", "Unlimited knowledge", "Unlimited conversations", "Priority support"],
    },
}


# ---- Request Models ----

class UpdateApiKeysRequest(BaseModel):
    gemini_key: Optional[str] = None
    openai_key: Optional[str] = None
    groq_key: Optional[str] = None


class SubscribeRequest(BaseModel):
    plan: str  # "free", "pro", "business"


# ---- Endpoints ----

@router.get("")
async def get_settings(current_user: dict = Depends(get_current_tenant)):
    """Get tenant settings including masked API keys, subscription, and usage."""
    db = get_database()
    tenant = await db.tenants.find_one({"_id": ObjectId(current_user["sub"])})
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    api_keys = tenant.get("api_keys", {})

    # Decrypt then mask for display
    decrypted = {
        "gemini_key": decrypt_key(api_keys.get("gemini_key")),
        "openai_key": decrypt_key(api_keys.get("openai_key")),
        "groq_key": decrypt_key(api_keys.get("groq_key")),
    }

    masked = {
        "gemini_key": mask_key(decrypted["gemini_key"]),
        "openai_key": mask_key(decrypted["openai_key"]),
        "groq_key": mask_key(decrypted["groq_key"]),
    }

    # Check which providers have keys configured
    configured_providers = {
        "gemini": bool(decrypted["gemini_key"]),
        "openai": bool(decrypted["openai_key"]),
        "groq": bool(decrypted["groq_key"]),
    }

    subscription = tenant.get("subscription", {})
    plan_slug = subscription.get("plan", "free")
    plan_info = SUBSCRIPTION_PLANS.get(plan_slug, SUBSCRIPTION_PLANS["free"])

    return success_response(data={
        "api_keys": masked,
        "configured_providers": configured_providers,
        "subscription": {
            "plan": plan_slug,
            "plan_name": plan_info["name"],
            "price_pkr": plan_info["price_pkr"],
            "status": subscription.get("status", "active"),
            "started_at": subscription.get("started_at"),
            "expires_at": subscription.get("expires_at"),
            "limits": subscription.get("limits", {}),
            "features": plan_info["features"],
        },
        "plans": SUBSCRIPTION_PLANS,
    })


@router.put("/api-keys")
async def update_api_keys(data: UpdateApiKeysRequest,
                          current_user: dict = Depends(get_current_tenant)):
    """Save or update tenant API keys (encrypted at rest)."""
    db = get_database()
    now = utc_now()

    update_fields = {}

    if data.gemini_key is not None:
        update_fields["api_keys.gemini_key"] = encrypt_key(data.gemini_key) if data.gemini_key else None

    if data.openai_key is not None:
        update_fields["api_keys.openai_key"] = encrypt_key(data.openai_key) if data.openai_key else None

    if data.groq_key is not None:
        update_fields["api_keys.groq_key"] = encrypt_key(data.groq_key) if data.groq_key else None

    if not update_fields:
        raise HTTPException(status_code=400, detail="No keys provided")

    update_fields["updated_at"] = now

    await db.tenants.update_one(
        {"_id": ObjectId(current_user["sub"])},
        {"$set": update_fields},
    )

    return success_response(message="API keys updated successfully")


@router.delete("/api-keys/{provider}")
async def delete_api_key(provider: str, current_user: dict = Depends(get_current_tenant)):
    """Remove a specific provider's API key."""
    key_map = {"gemini": "gemini_key", "openai": "openai_key", "groq": "groq_key"}
    field = key_map.get(provider)
    if not field:
        raise HTTPException(status_code=400, detail="Invalid provider")

    db = get_database()
    await db.tenants.update_one(
        {"_id": ObjectId(current_user["sub"])},
        {"$set": {f"api_keys.{field}": None, "updated_at": utc_now()}},
    )

    return success_response(message=f"{provider.title()} API key removed")


@router.post("/subscribe")
async def subscribe(data: SubscribeRequest,
                    current_user: dict = Depends(get_current_tenant)):
    """Change subscription plan."""
    if data.plan not in SUBSCRIPTION_PLANS:
        raise HTTPException(status_code=400, detail="Invalid plan")

    plan = SUBSCRIPTION_PLANS[data.plan]
    db = get_database()
    now = utc_now()

    subscription = {
        "plan": data.plan,
        "status": "active",
        "started_at": now,
        "expires_at": None,  # Will be set when payment integration is live
        "limits": {
            "max_agents": plan["max_agents"],
            "max_knowledge_items": plan["max_knowledge_items"],
            "max_conversations_per_month": plan["max_conversations_per_month"],
            "channels": plan["channels"],
        },
    }

    await db.tenants.update_one(
        {"_id": ObjectId(current_user["sub"])},
        {"$set": {"subscription": subscription, "updated_at": now}},
    )

    return success_response(message=f"Subscribed to {plan['name']} plan")


@router.get("/plans")
async def get_plans():
    """Get all available subscription plans (public endpoint)."""
    return success_response(data=SUBSCRIPTION_PLANS)


@router.get("/usage")
async def get_usage(current_user: dict = Depends(get_current_tenant)):
    """Get current month's usage statistics."""
    db = get_database()
    tenant_id = current_user["sub"]

    # Get current month boundaries
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # Count conversations this month
    conversation_count = await db.conversations.count_documents({
        "tenant_id": ObjectId(tenant_id),
        "started_at": {"$gte": month_start},
    })

    # Count agents
    agent_count = await db.agents.count_documents({"tenant_id": ObjectId(tenant_id)})

    # Count knowledge items
    knowledge_count = await db.knowledge_items.count_documents({"tenant_id": ObjectId(tenant_id)})

    # Get total tokens used this month from usage_logs
    pipeline = [
        {"$match": {
            "tenant_id": ObjectId(tenant_id),
            "created_at": {"$gte": month_start},
        }},
        {"$group": {
            "_id": None,
            "total_tokens": {"$sum": "$total_tokens"},
            "total_calls": {"$sum": 1},
            "cost_usd": {"$sum": "$estimated_cost_usd"},
        }},
    ]
    usage_agg = await db.usage_logs.aggregate(pipeline).to_list(1)
    usage_data = usage_agg[0] if usage_agg else {"total_tokens": 0, "total_calls": 0, "cost_usd": 0}

    # Get subscription limits
    tenant = await db.tenants.find_one({"_id": ObjectId(tenant_id)}, {"subscription": 1})
    limits = tenant.get("subscription", {}).get("limits", {})

    return success_response(data={
        "conversations_this_month": conversation_count,
        "conversations_limit": limits.get("max_conversations_per_month", 100),
        "agents_count": agent_count,
        "agents_limit": limits.get("max_agents", 1),
        "knowledge_items": knowledge_count,
        "knowledge_limit": limits.get("max_knowledge_items", 10),
        "total_tokens_used": usage_data.get("total_tokens", 0),
        "total_api_calls": usage_data.get("total_calls", 0),
        "estimated_cost_usd": round(usage_data.get("cost_usd", 0), 4),
    })


# ---- Profile, Password, Language, Account ----

class UpdateProfileRequest(BaseModel):
    business_name: Optional[str] = None
    owner_name: Optional[str] = None
    phone: Optional[str] = None
    city: Optional[str] = None
    business_type: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class LanguageRequest(BaseModel):
    language: str


@router.put("/profile")
async def update_profile(data: UpdateProfileRequest,
                         current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    update_data["updated_at"] = utc_now()
    await db.tenants.update_one(
        {"_id": ObjectId(current_user["sub"])},
        {"$set": update_data},
    )

    return success_response(message="Profile updated successfully")


@router.put("/password")
async def change_password(data: ChangePasswordRequest,
                          current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    tenant = await db.tenants.find_one({"_id": ObjectId(current_user["sub"])})
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    if not AuthService.verify_password(data.current_password, tenant["password_hash"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    new_hash = AuthService.hash_password(data.new_password)
    await db.tenants.update_one(
        {"_id": tenant["_id"]},
        {"$set": {"password_hash": new_hash, "updated_at": utc_now()}},
    )

    return success_response(message="Password changed successfully")


@router.put("/language")
async def update_language(data: LanguageRequest,
                          current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    await db.tenants.update_one(
        {"_id": ObjectId(current_user["sub"])},
        {"$set": {"language": data.language, "updated_at": utc_now()}},
    )

    return success_response(message="Language preference updated")


@router.delete("/account")
async def delete_account(current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    tenant_id = ObjectId(current_user["sub"])

    # Delete all tenant data
    await db.agents.delete_many({"tenant_id": tenant_id})
    await db.knowledge_items.delete_many({"tenant_id": tenant_id})
    await db.conversations.delete_many({"tenant_id": tenant_id})
    await db.messages.delete_many({"tenant_id": tenant_id})
    await db.usage_logs.delete_many({"tenant_id": tenant_id})
    await db.tenants.delete_one({"_id": tenant_id})

    return success_response(message="Account deleted successfully")
