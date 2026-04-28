from fastapi import APIRouter, HTTPException, Depends, Query
from backend.dependencies import get_current_tenant
from backend.utils.helpers import success_response, paginate, objectid_to_str
from backend.database import get_database
from bson import ObjectId
from datetime import datetime, timedelta, timezone
import math

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview")
async def get_overview(
    agent_id: str = None,
    start: str = None,
    end: str = None,
    current_user: dict = Depends(get_current_tenant),
):
    db = get_database()
    tenant_id = current_user["sub"]

    match = {"tenant_id": ObjectId(tenant_id)}
    if agent_id:
        match["agent_id"] = ObjectId(agent_id)

    if start:
        match["started_at"] = {"$gte": datetime.fromisoformat(start)}
    if end:
        match.setdefault("started_at", {})["$lte"] = datetime.fromisoformat(end)

    # Total conversations
    total_conversations = await db.conversations.count_documents(match)

    # Aggregate totals
    pipeline = [
        {"$match": match},
        {"$group": {
            "_id": None,
            "total_messages": {"$sum": "$total_messages"},
            "total_tokens": {"$sum": "$total_tokens"},
            "total_credits": {"$sum": "$total_credits_used"},
        }},
    ]
    result = await db.conversations.aggregate(pipeline).to_list(1)
    agg = result[0] if result else {}

    # Channel breakdown
    channel_pipeline = [
        {"$match": match},
        {"$group": {"_id": "$channel", "count": {"$sum": 1}}},
    ]
    channels = await db.conversations.aggregate(channel_pipeline).to_list(10)
    by_channel = {c["_id"]: c["count"] for c in channels}
    top_channel = max(by_channel, key=by_channel.get) if by_channel else None

    # Conversations over time (group by date)
    time_pipeline = [
        {"$match": match},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$started_at"}},
            "count": {"$sum": 1},
        }},
        {"$sort": {"_id": 1}},
    ]
    time_data = await db.conversations.aggregate(time_pipeline).to_list(90)

    # Agent message breakdown
    agent_pipeline = [
        {"$match": match},
        {"$group": {"_id": "$agent_id", "count": {"$sum": "$total_messages"}}},
    ]
    agents_agg = await db.conversations.aggregate(agent_pipeline).to_list(20)
    agent_messages = []
    for a in agents_agg:
        agent_doc = await db.agents.find_one({"_id": a["_id"]}, {"name": 1})
        agent_messages.append({
            "name": agent_doc["name"] if agent_doc else "Unknown",
            "count": a["count"],
        })

    # Credits over time
    credits_match = {"tenant_id": ObjectId(tenant_id), "type": "usage"}
    if start:
        credits_match["created_at"] = {"$gte": datetime.fromisoformat(start)}
    credits_pipeline = [
        {"$match": credits_match},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
            "credits": {"$sum": {"$abs": "$amount"}},
        }},
        {"$sort": {"_id": 1}},
    ]
    credits_data = await db.credit_transactions.aggregate(credits_pipeline).to_list(90)

    return success_response(data={
        "total_conversations": total_conversations,
        "total_messages": agg.get("total_messages", 0),
        "total_tokens": agg.get("total_tokens", 0),
        "credits_used": agg.get("total_credits", 0),
        "top_channel": top_channel,
        "conversations_by_channel": by_channel,
        "conversations_over_time": {
            "labels": [t["_id"] for t in time_data],
            "values": [t["count"] for t in time_data],
        },
        "channel_distribution": by_channel,
        "agent_messages": agent_messages,
        "credits_over_time": {
            "labels": [c["_id"] for c in credits_data],
            "values": [c["credits"] for c in credits_data],
        },
    })


@router.get("/conversations")
async def list_conversations(
    page: int = 1,
    limit: int = 20,
    agent_id: str = None,
    channel: str = None,
    current_user: dict = Depends(get_current_tenant),
):
    db = get_database()
    query = {"tenant_id": ObjectId(current_user["sub"])}
    if agent_id:
        query["agent_id"] = ObjectId(agent_id)
    if channel:
        query["channel"] = channel

    total = await db.conversations.count_documents(query)
    skip = (page - 1) * limit

    cursor = db.conversations.find(
        query, {"messages": {"$slice": -2}}
    ).sort("last_message_at", -1).skip(skip).limit(limit)

    conversations = []
    async for conv in cursor:
        conversations.append(objectid_to_str(conv))

    return success_response(
        data=conversations,
        pagination=paginate(page, limit, total),
    )


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str,
                           current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    conv = await db.conversations.find_one({
        "_id": ObjectId(conversation_id),
        "tenant_id": ObjectId(current_user["sub"]),
    })
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return success_response(data=objectid_to_str(conv))


@router.patch("/conversations/{conversation_id}/takeover")
async def toggle_takeover(conversation_id: str,
                          current_user: dict = Depends(get_current_tenant)):
    """Toggle human takeover on a conversation."""
    db = get_database()
    conv = await db.conversations.find_one({
        "_id": ObjectId(conversation_id),
        "tenant_id": ObjectId(current_user["sub"]),
    })
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    new_state = not conv.get("is_human_takeover", False)
    await db.conversations.update_one(
        {"_id": ObjectId(conversation_id)},
        {"$set": {"is_human_takeover": new_state}},
    )
    return success_response(
        data={"is_human_takeover": new_state},
        message=f"Human takeover {'enabled' if new_state else 'disabled'}",
    )


@router.post("/conversations/{conversation_id}/reply")
async def human_reply(conversation_id: str,
                      data: dict,
                      current_user: dict = Depends(get_current_tenant)):
    """Send a message as a human agent."""
    db = get_database()
    from backend.utils.helpers import utc_now
    now = utc_now()

    conv = await db.conversations.find_one({
        "_id": ObjectId(conversation_id),
        "tenant_id": ObjectId(current_user["sub"]),
    })
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    message_text = data.get("message", "").strip()
    if not message_text:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    human_msg = {
        "role": "assistant",
        "content": message_text,
        "is_human": True,
        "agent_name": current_user.get("email", "Agent"),
        "timestamp": now.isoformat(),
        "tokens_used": 0,
    }

    await db.conversations.update_one(
        {"_id": ObjectId(conversation_id)},
        {
            "$push": {"messages": human_msg},
            "$inc": {"total_messages": 1},
            "$set": {"last_message_at": now},
        },
    )

    return success_response(data=human_msg, message="Message sent")


@router.patch("/conversations/{conversation_id}/status")
async def update_conversation_status(conversation_id: str,
                                     data: dict,
                                     current_user: dict = Depends(get_current_tenant)):
    """Close or reopen a conversation."""
    db = get_database()
    new_status = data.get("status", "closed")
    if new_status not in ("active", "closed"):
        raise HTTPException(status_code=400, detail="Invalid status")

    result = await db.conversations.update_one(
        {
            "_id": ObjectId(conversation_id),
            "tenant_id": ObjectId(current_user["sub"]),
        },
        {"$set": {"status": new_status}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return success_response(message=f"Conversation {new_status}")


@router.get("/credits-usage")
async def credits_usage(period: str = "7d",
                        current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    days = int(period.replace("d", "")) if period.endswith("d") else 7
    start_date = datetime.now(timezone.utc) - timedelta(days=days)

    pipeline = [
        {"$match": {
            "tenant_id": ObjectId(current_user["sub"]),
            "type": "usage",
            "created_at": {"$gte": start_date},
        }},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
            "credits": {"$sum": {"$abs": "$amount"}},
        }},
        {"$sort": {"_id": 1}},
    ]
    result = await db.credit_transactions.aggregate(pipeline).to_list(days)
    return success_response(data=[
        {"date": r["_id"], "credits_used": r["credits"]} for r in result
    ])


@router.get("/peak-hours")
async def peak_hours(current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    pipeline = [
        {"$match": {"tenant_id": ObjectId(current_user["sub"])}},
        {"$group": {
            "_id": {
                "hour": {"$hour": "$started_at"},
                "day": {"$dayOfWeek": "$started_at"},
            },
            "count": {"$sum": 1},
        }},
        {"$sort": {"count": -1}},
    ]
    result = await db.conversations.aggregate(pipeline).to_list(168)
    return success_response(data=[
        {"hour": r["_id"]["hour"], "day": r["_id"]["day"], "count": r["count"]}
        for r in result
    ])


@router.get("/export")
async def export_analytics(
    format: str = "csv",
    start: str = None,
    end: str = None,
    current_user: dict = Depends(get_current_tenant),
):
    db = get_database()
    query = {"tenant_id": ObjectId(current_user["sub"])}
    if start:
        query["started_at"] = {"$gte": datetime.fromisoformat(start)}
    if end:
        query.setdefault("started_at", {})["$lte"] = datetime.fromisoformat(end)

    cursor = db.conversations.find(query).sort("started_at", -1)
    rows = []
    async for conv in cursor:
        rows.append({
            "conversation_id": str(conv["_id"]),
            "agent_id": str(conv["agent_id"]),
            "channel": conv.get("channel", ""),
            "customer_id": conv.get("customer_id", ""),
            "total_messages": conv.get("total_messages", 0),
            "total_credits": conv.get("total_credits_used", 0),
            "started_at": conv.get("started_at", ""),
            "last_message_at": conv.get("last_message_at", ""),
        })

    if format == "csv":
        import csv
        import io
        from fastapi.responses import StreamingResponse

        output = io.StringIO()
        if rows:
            writer = csv.DictWriter(output, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=analytics.csv"},
        )

    return success_response(data=rows)
