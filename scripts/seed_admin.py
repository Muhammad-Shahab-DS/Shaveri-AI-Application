#!/usr/bin/env python3
"""Create the first super admin user."""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import settings
from backend.services.auth_service import AuthService
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone


async def seed_admin():
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB_NAME]

    # Check if admin exists
    existing = await db.users.find_one({"role": "super_admin"})
    if existing:
        print(f"Super admin already exists: {existing['email']}")
        client.close()
        return

    admin = {
        "name": "Shaveri Admin",
        "email": "admin@shaveri.ai",
        "password_hash": AuthService.hash_password("ShaveriAdmin@2026"),
        "role": "super_admin",
        "created_at": datetime.now(timezone.utc),
    }

    await db.users.insert_one(admin)
    print("Super admin created successfully!")
    print(f"  Email: admin@shaveri.ai")
    print(f"  Password: ShaveriAdmin@2026")
    print("  ⚠ Change the password after first login!")

    # Seed default plans
    plans = [
        {
            "name": "Starter",
            "slug": "starter",
            "price_pkr": 2999,
            "billing_cycle": "monthly",
            "features": {
                "max_agents": 1,
                "max_knowledge_items": 100,
                "max_messages_per_month": 500,
                "channels": ["widget"],
                "scraping": True,
                "file_upload": True,
                "whatsapp": False,
                "instagram": False,
                "priority_support": False,
                "included_credits": 1000,
            },
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
        },
        {
            "name": "Pro",
            "slug": "pro",
            "price_pkr": 6999,
            "billing_cycle": "monthly",
            "features": {
                "max_agents": 3,
                "max_knowledge_items": 500,
                "max_messages_per_month": 2000,
                "channels": ["widget", "whatsapp", "instagram"],
                "scraping": True,
                "file_upload": True,
                "whatsapp": True,
                "instagram": True,
                "priority_support": False,
                "included_credits": 3000,
            },
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
        },
        {
            "name": "Business",
            "slug": "business",
            "price_pkr": 14999,
            "billing_cycle": "monthly",
            "features": {
                "max_agents": 10,
                "max_knowledge_items": -1,
                "max_messages_per_month": -1,
                "channels": ["widget", "whatsapp", "instagram"],
                "scraping": True,
                "file_upload": True,
                "whatsapp": True,
                "instagram": True,
                "priority_support": True,
                "included_credits": 8000,
            },
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
        },
    ]

    existing_plans = await db.plans.count_documents({})
    if existing_plans == 0:
        await db.plans.insert_many(plans)
        print("Default plans seeded: Starter, Pro, Business")
    else:
        print(f"Plans already exist ({existing_plans} plans)")

    client.close()


if __name__ == "__main__":
    asyncio.run(seed_admin())
