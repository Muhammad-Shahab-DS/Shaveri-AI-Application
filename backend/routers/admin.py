from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional
from backend.dependencies import get_super_admin
from backend.services.billing_service import BillingService
from backend.utils.helpers import success_response, paginate, objectid_to_str, utc_now
from backend.database import get_database
from bson import ObjectId
from datetime import datetime, timedelta, timezone

router = APIRouter(prefix="/api/admin", tags=["Admin"])


class TenantStatusRequest(BaseModel):
    status: str


class AddCreditsRequest(BaseModel):
    amount: int
    reason: str


class CreatePlanRequest(BaseModel):
    name: str
    slug: str
    price_pkr: int
    billing_cycle: str = "monthly"
    features: dict
    is_active: bool = True


class UpdatePlanRequest(BaseModel):
    name: Optional[str] = None
    price_pkr: Optional[int] = None
    features: Optional[dict] = None
    is_active: Optional[bool] = None


@router.get("/stats")
async def admin_stats(admin: dict = Depends(get_super_admin)):
    db = get_database()
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = now - timedelta(days=7)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    total_tenants = await db.tenants.count_documents({})
    active_tenants = await db.tenants.count_documents({"status": "active"})
    suspended_tenants = await db.tenants.count_documents({"status": "suspended"})

    conversations_today = await db.conversations.count_documents(
        {"started_at": {"$gte": today_start}},
    )

    new_registrations_week = await db.tenants.count_documents(
        {"created_at": {"$gte": week_start}},
    )

    # Monthly revenue
    revenue_pipeline = [
        {"$match": {"status": "success", "created_at": {"$gte": month_start}}},
        {"$group": {"_id": None, "total": {"$sum": "$amount_pkr"}}},
    ]
    revenue = await db.payment_orders.aggregate(revenue_pipeline).to_list(1)
    monthly_revenue = revenue[0]["total"] if revenue else 0

    # Credits sold this month
    credits_pipeline = [
        {"$match": {"type": "purchase", "created_at": {"$gte": month_start}}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}},
    ]
    credits = await db.credit_transactions.aggregate(credits_pipeline).to_list(1)
    credits_sold = credits[0]["total"] if credits else 0

    return success_response(data={
        "total_tenants": total_tenants,
        "active_tenants": active_tenants,
        "suspended_tenants": suspended_tenants,
        "conversations_today": conversations_today,
        "new_registrations_week": new_registrations_week,
        "monthly_revenue_pkr": monthly_revenue,
        "credits_sold_month": credits_sold,
    })


@router.get("/tenants")
async def list_tenants(
    page: int = 1,
    limit: int = 20,
    status: str = None,
    search: str = None,
    admin: dict = Depends(get_super_admin),
):
    db = get_database()
    query = {}
    if status:
        query["status"] = status
    if search:
        query["$or"] = [
            {"business_name": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}},
            {"phone": {"$regex": search, "$options": "i"}},
        ]

    total = await db.tenants.count_documents(query)
    skip = (page - 1) * limit

    cursor = db.tenants.find(
        query, {"password_hash": 0},
    ).sort("created_at", -1).skip(skip).limit(limit)

    tenants = []
    async for t in cursor:
        tenants.append(objectid_to_str(t))

    return success_response(
        data=tenants,
        pagination=paginate(page, limit, total),
    )


@router.get("/tenants/{tenant_id}")
async def get_tenant(tenant_id: str, admin: dict = Depends(get_super_admin)):
    db = get_database()
    tenant = await db.tenants.find_one(
        {"_id": ObjectId(tenant_id)},
        {"password_hash": 0},
    )
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return success_response(data=objectid_to_str(tenant))


@router.patch("/tenants/{tenant_id}/status")
async def update_tenant_status(tenant_id: str, data: TenantStatusRequest,
                               admin: dict = Depends(get_super_admin)):
    db = get_database()
    result = await db.tenants.update_one(
        {"_id": ObjectId(tenant_id)},
        {"$set": {"status": data.status, "updated_at": utc_now()}},
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return success_response(message=f"Tenant {data.status}")


@router.post("/tenants/{tenant_id}/credits")
async def admin_add_credits(tenant_id: str, data: AddCreditsRequest,
                            admin: dict = Depends(get_super_admin)):
    result = await BillingService.add_credits(
        tenant_id, data.amount,
        f"Admin adjustment: {data.reason}",
    )
    if not result:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return success_response(message=f"Added {data.amount} credits")


@router.get("/revenue")
async def get_revenue(month: str = None, admin: dict = Depends(get_super_admin)):
    db = get_database()
    now = datetime.now(timezone.utc)

    if month:
        year, m = month.split("-")
        start = datetime(int(year), int(m), 1, tzinfo=timezone.utc)
        if int(m) == 12:
            end = datetime(int(year) + 1, 1, 1, tzinfo=timezone.utc)
        else:
            end = datetime(int(year), int(m) + 1, 1, tzinfo=timezone.utc)
    else:
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end = now

    pipeline = [
        {"$match": {"status": "success", "created_at": {"$gte": start, "$lt": end}}},
        {"$group": {
            "_id": "$payment_method",
            "total": {"$sum": "$amount_pkr"},
            "count": {"$sum": 1},
        }},
    ]
    result = await db.payment_orders.aggregate(pipeline).to_list(10)

    return success_response(data={
        "by_method": {r["_id"]: {"total_pkr": r["total"], "count": r["count"]} for r in result},
        "total_pkr": sum(r["total"] for r in result),
    })


@router.get("/payment-orders")
async def list_payment_orders(
    page: int = 1,
    limit: int = 20,
    status: str = None,
    admin: dict = Depends(get_super_admin),
):
    db = get_database()
    query = {}
    if status:
        query["status"] = status

    total = await db.payment_orders.count_documents(query)
    skip = (page - 1) * limit

    cursor = db.payment_orders.find(query).sort("created_at", -1).skip(skip).limit(limit)
    orders = []
    async for order in cursor:
        orders.append(objectid_to_str(order))

    return success_response(
        data=orders,
        pagination=paginate(page, limit, total),
    )


@router.get("/plans")
async def admin_list_plans(admin: dict = Depends(get_super_admin)):
    db = get_database()
    cursor = db.plans.find().sort("price_pkr", 1)
    plans = []
    async for plan in cursor:
        plans.append(objectid_to_str(plan))
    return success_response(data=plans)


@router.post("/plans")
async def create_plan(data: CreatePlanRequest, admin: dict = Depends(get_super_admin)):
    db = get_database()
    plan = {
        "name": data.name,
        "slug": data.slug,
        "price_pkr": data.price_pkr,
        "billing_cycle": data.billing_cycle,
        "features": data.features,
        "is_active": data.is_active,
        "created_at": utc_now(),
    }
    result = await db.plans.insert_one(plan)
    plan["_id"] = result.inserted_id
    return success_response(data=objectid_to_str(plan), message="Plan created")


@router.patch("/plans/{plan_id}")
async def update_plan(plan_id: str, data: UpdatePlanRequest,
                      admin: dict = Depends(get_super_admin)):
    db = get_database()
    update = {k: v for k, v in data.model_dump().items() if v is not None}
    if not update:
        raise HTTPException(status_code=400, detail="No fields to update")

    result = await db.plans.find_one_and_update(
        {"_id": ObjectId(plan_id)},
        {"$set": update},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Plan not found")
    return success_response(data=objectid_to_str(result), message="Plan updated")


@router.get("/system-logs")
async def get_system_logs(admin: dict = Depends(get_super_admin)):
    db = get_database()
    # Return recent scraping jobs as system activity
    cursor = db.scraping_jobs.find().sort("created_at", -1).limit(50)
    logs = []
    async for log in cursor:
        logs.append(objectid_to_str(log))
    return success_response(data=logs)
