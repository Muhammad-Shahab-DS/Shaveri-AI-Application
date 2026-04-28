import certifi
from motor.motor_asyncio import AsyncIOMotorClient
from backend.config import settings

client: AsyncIOMotorClient = None
db = None


async def connect_to_mongo():
    global client, db
    client = AsyncIOMotorClient(
        settings.MONGODB_URL,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
        tlsCAFile=certifi.where(),
    )
    db = client[settings.MONGODB_DB_NAME]

    # Verify connection
    try:
        await client.admin.command("ping")
        print(f"Connected to MongoDB: {settings.MONGODB_DB_NAME}")
    except Exception as e:
        print(f"WARNING: MongoDB connection failed: {e}")
        print("The app will start but database operations will fail.")
        return

    # Create indexes
    try:
        await db.tenants.create_index("email", unique=True)
        await db.users.create_index("email", unique=True)
        await db.agents.create_index("tenant_id")
        await db.knowledge_items.create_index([("tenant_id", 1), ("agent_id", 1)])
        await db.knowledge_chunks.create_index([("tenant_id", 1), ("agent_id", 1)])
        await db.conversations.create_index([("tenant_id", 1), ("agent_id", 1)])
        await db.conversations.create_index("customer_id")
        await db.credit_transactions.create_index("tenant_id")
        await db.payment_orders.create_index("tenant_id")
        await db.usage_logs.create_index([("tenant_id", 1), ("created_at", -1)])
        await db.usage_logs.create_index("agent_id")
        await db.scraping_jobs.create_index([("tenant_id", 1), ("agent_id", 1)])
    except Exception as e:
        print(f"WARNING: Failed to create indexes: {e}")


async def close_mongo_connection():
    global client
    if client:
        client.close()
        print("MongoDB connection closed")


def get_database():
    return db
