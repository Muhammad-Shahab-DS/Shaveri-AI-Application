from fastapi import APIRouter, HTTPException, Depends
from backend.dependencies import get_current_tenant
from backend.utils.helpers import success_response, utc_now, objectid_to_str
from backend.database import get_database
from backend.routers.settings import SUBSCRIPTION_PLANS
from bson import ObjectId
from datetime import timezone

router = APIRouter(prefix="/api/billing", tags=["Billing"])


@router.get("/overview")
async def billing_overview(current_user: dict = Depends(get_current_tenant)):
    """Full billing overview: subscription + usage + limits."""
    db = get_database()
    tenant_id = current_user["sub"]
    tenant = await db.tenants.find_one({"_id": ObjectId(tenant_id)})
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    now = utc_now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # Subscription info
    subscription = tenant.get("subscription", {})
    plan_slug = subscription.get("plan", "free")
    plan_info = SUBSCRIPTION_PLANS.get(plan_slug, SUBSCRIPTION_PLANS["free"])

    # Usage this month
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
    usage = usage_agg[0] if usage_agg else {"total_tokens": 0, "total_calls": 0, "cost_usd": 0}

    # Counts
    conversation_count = await db.conversations.count_documents({
        "tenant_id": ObjectId(tenant_id),
        "started_at": {"$gte": month_start},
    })
    agent_count = await db.agents.count_documents({"tenant_id": ObjectId(tenant_id)})
    knowledge_count = await db.knowledge_items.count_documents({"tenant_id": ObjectId(tenant_id)})

    limits = subscription.get("limits", {})

    return success_response(data={
        "subscription": {
            "plan": plan_slug,
            "plan_name": plan_info["name"],
            "price_pkr": plan_info["price_pkr"],
            "status": subscription.get("status", "active"),
            "started_at": subscription.get("started_at"),
            "features": plan_info["features"],
        },
        "usage": {
            "conversations": conversation_count,
            "conversations_limit": limits.get("max_conversations_per_month", 100),
            "agents": agent_count,
            "agents_limit": limits.get("max_agents", 1),
            "knowledge_items": knowledge_count,
            "knowledge_limit": limits.get("max_knowledge_items", 10),
            "total_tokens": usage.get("total_tokens", 0),
            "total_api_calls": usage.get("total_calls", 0),
            "estimated_cost_usd": round(usage.get("cost_usd", 0), 4),
        },
        "plans": SUBSCRIPTION_PLANS,
    })


@router.get("/usage/history")
async def usage_history(days: int = 30,
                        current_user: dict = Depends(get_current_tenant)):
    """Daily usage breakdown for charts."""
    from datetime import timedelta
    db = get_database()
    tenant_id = current_user["sub"]
    now = utc_now()
    start = now - timedelta(days=days)

    pipeline = [
        {"$match": {
            "tenant_id": ObjectId(tenant_id),
            "created_at": {"$gte": start},
        }},
        {"$group": {
            "_id": {
                "$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}
            },
            "tokens": {"$sum": "$total_tokens"},
            "calls": {"$sum": 1},
            "cost": {"$sum": "$estimated_cost_usd"},
        }},
        {"$sort": {"_id": 1}},
    ]
    results = await db.usage_logs.aggregate(pipeline).to_list(days + 1)

    return success_response(data=[
        {
            "date": r["_id"],
            "tokens": r["tokens"],
            "calls": r["calls"],
            "cost_usd": round(r["cost"], 6),
        }
        for r in results
    ])


@router.get("/usage/by-model")
async def usage_by_model(current_user: dict = Depends(get_current_tenant)):
    """Usage breakdown by AI model for current month."""
    db = get_database()
    tenant_id = current_user["sub"]
    now = utc_now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    pipeline = [
        {"$match": {
            "tenant_id": ObjectId(tenant_id),
            "created_at": {"$gte": month_start},
        }},
        {"$group": {
            "_id": "$model_used",
            "tokens": {"$sum": "$total_tokens"},
            "calls": {"$sum": 1},
            "cost": {"$sum": "$estimated_cost_usd"},
        }},
        {"$sort": {"cost": -1}},
    ]
    results = await db.usage_logs.aggregate(pipeline).to_list(20)

    return success_response(data=[
        {
            "model": r["_id"],
            "tokens": r["tokens"],
            "calls": r["calls"],
            "cost_usd": round(r["cost"], 6),
        }
        for r in results
    ])


@router.get("/usage/by-agent")
async def usage_by_agent(current_user: dict = Depends(get_current_tenant)):
    """Usage breakdown by agent for current month."""
    db = get_database()
    tenant_id = current_user["sub"]
    now = utc_now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    pipeline = [
        {"$match": {
            "tenant_id": ObjectId(tenant_id),
            "created_at": {"$gte": month_start},
        }},
        {"$group": {
            "_id": "$agent_id",
            "tokens": {"$sum": "$total_tokens"},
            "calls": {"$sum": 1},
            "cost": {"$sum": "$estimated_cost_usd"},
        }},
        {"$sort": {"cost": -1}},
    ]
    results = await db.usage_logs.aggregate(pipeline).to_list(50)

    # Get agent names
    agent_ids = [r["_id"] for r in results if r["_id"]]
    agents = {}
    if agent_ids:
        cursor = db.agents.find(
            {"_id": {"$in": [ObjectId(aid) if isinstance(aid, str) else aid for aid in agent_ids]}},
            {"name": 1},
        )
        async for a in cursor:
            agents[str(a["_id"])] = a["name"]

    return success_response(data=[
        {
            "agent_id": str(r["_id"]) if r["_id"] else None,
            "agent_name": agents.get(str(r["_id"]), "Unknown"),
            "tokens": r["tokens"],
            "calls": r["calls"],
            "cost_usd": round(r["cost"], 6),
        }
        for r in results
    ])
