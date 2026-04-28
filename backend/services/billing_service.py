from bson import ObjectId
from backend.database import get_database
from backend.utils.helpers import utc_now, objectid_to_str
from backend.models.billing import CREDIT_PACKAGES


class BillingService:
    @staticmethod
    async def get_plans() -> list:
        db = get_database()
        cursor = db.plans.find({"is_active": True}).sort("price_pkr", 1)
        plans = []
        async for plan in cursor:
            plans.append(objectid_to_str(plan))
        return plans

    @staticmethod
    async def get_plan(plan_id: str) -> dict:
        db = get_database()
        plan = await db.plans.find_one({"_id": ObjectId(plan_id)})
        return objectid_to_str(plan) if plan else None

    @staticmethod
    async def subscribe(tenant_id: str, plan_id: str) -> dict:
        db = get_database()
        plan = await db.plans.find_one({"_id": ObjectId(plan_id)})
        if not plan:
            return None

        now = utc_now()
        from datetime import timedelta
        expires_at = now + timedelta(days=30)

        subscription = {
            "plan_id": ObjectId(plan_id),
            "plan_name": plan["name"],
            "status": "active",
            "started_at": now,
            "expires_at": expires_at,
            "auto_renew": True,
        }

        included_credits = plan.get("features", {}).get("included_credits", 0)

        result = await db.tenants.find_one_and_update(
            {"_id": ObjectId(tenant_id)},
            {
                "$set": {"subscription": subscription, "updated_at": now},
                "$inc": {"credits.balance": included_credits, "credits.total_purchased": included_credits},
            },
            return_document=True,
        )

        if included_credits > 0:
            await db.credit_transactions.insert_one({
                "tenant_id": ObjectId(tenant_id),
                "type": "bonus",
                "amount": included_credits,
                "balance_before": result["credits"]["balance"] - included_credits,
                "balance_after": result["credits"]["balance"],
                "description": f"Included credits - {plan['name']} plan",
                "payment_method": None,
                "created_at": now,
            })

        return objectid_to_str(result) if result else None

    @staticmethod
    async def get_credit_balance(tenant_id: str) -> dict:
        db = get_database()
        tenant = await db.tenants.find_one(
            {"_id": ObjectId(tenant_id)},
            {"credits": 1},
        )
        return tenant.get("credits", {}) if tenant else {}

    @staticmethod
    async def add_credits(tenant_id: str, credits: int, description: str,
                          payment_method: str = None, payment_reference: str = None) -> dict:
        db = get_database()
        now = utc_now()

        result = await db.tenants.find_one_and_update(
            {"_id": ObjectId(tenant_id)},
            {
                "$inc": {"credits.balance": credits, "credits.total_purchased": credits},
                "$set": {"credits.last_recharged_at": now, "updated_at": now},
            },
            return_document=True,
        )

        if result:
            await db.credit_transactions.insert_one({
                "tenant_id": ObjectId(tenant_id),
                "type": "purchase",
                "amount": credits,
                "balance_before": result["credits"]["balance"] - credits,
                "balance_after": result["credits"]["balance"],
                "description": description,
                "payment_reference": payment_reference,
                "payment_method": payment_method,
                "created_at": now,
            })

        return objectid_to_str(result) if result else None

    @staticmethod
    async def deduct_credits(tenant_id: str, credits: int,
                             conversation_id: str, description: str) -> bool:
        db = get_database()
        now = utc_now()

        result = await db.tenants.find_one_and_update(
            {"_id": ObjectId(tenant_id), "credits.balance": {"$gte": credits}},
            {
                "$inc": {"credits.balance": -credits, "credits.total_used": credits},
                "$set": {"updated_at": now},
            },
            return_document=True,
        )

        if not result:
            return False

        await db.credit_transactions.insert_one({
            "tenant_id": ObjectId(tenant_id),
            "type": "usage",
            "amount": -credits,
            "balance_before": result["credits"]["balance"] + credits,
            "balance_after": result["credits"]["balance"],
            "description": description,
            "conversation_id": ObjectId(conversation_id) if conversation_id else None,
            "created_at": now,
        })

        return True

    @staticmethod
    async def get_transactions(tenant_id: str, page: int = 1, limit: int = 20,
                               type_filter: str = None) -> tuple:
        db = get_database()
        query = {"tenant_id": ObjectId(tenant_id)}
        if type_filter:
            query["type"] = type_filter

        total = await db.credit_transactions.count_documents(query)
        skip = (page - 1) * limit
        cursor = db.credit_transactions.find(query).sort("created_at", -1).skip(skip).limit(limit)

        transactions = []
        async for txn in cursor:
            transactions.append(objectid_to_str(txn))

        return transactions, total

    @staticmethod
    async def create_payment_order(tenant_id: str, order_type: str, amount_pkr: int,
                                   payment_method: str, credits_to_add: int = 0,
                                   plan_id: str = None) -> dict:
        db = get_database()
        now = utc_now()

        import uuid
        order_ref = f"SHV_{uuid.uuid4().hex[:12].upper()}"

        order = {
            "tenant_id": ObjectId(tenant_id),
            "type": order_type,
            "amount_pkr": amount_pkr,
            "credits_to_add": credits_to_add,
            "plan_id": ObjectId(plan_id) if plan_id else None,
            "payment_method": payment_method,
            "status": "pending",
            "gateway_reference": order_ref,
            "gateway_response": {},
            "created_at": now,
            "completed_at": None,
        }

        result = await db.payment_orders.insert_one(order)
        order["_id"] = result.inserted_id
        return objectid_to_str(order)
