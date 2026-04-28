import uuid
from bson import ObjectId
from backend.database import get_database
from backend.utils.helpers import utc_now, objectid_to_str


class AgentService:
    @staticmethod
    async def create_agent(tenant_id: str, data: dict) -> dict:
        db = get_database()
        now = utc_now()

        widget_id = uuid.uuid4().hex[:16]
        whatsapp_verify_token = uuid.uuid4().hex

        agent_doc = {
            "tenant_id": ObjectId(tenant_id),
            "name": data["name"],
            "description": data.get("description", ""),
            "status": "active",
            "language_mode": data.get("language_mode", "auto"),
            "persona": data.get("persona", {
                "name": "AI Assistant",
                "greeting": "Hello! How can I help you today?",
                "tone": "friendly",
                "fallback_message": "I'm not sure about that. Could you please rephrase?",
            }),
            "ai_config": data.get("ai_config", {
                "model_provider": "gemini",
                "model_name": "gemini-1.5-flash",
                "temperature": 0.7,
                "max_tokens": 500,
                "system_prompt_override": None,
            }),
            "knowledge_base": {
                "total_chunks": 0,
                "last_updated": None,
                "sources": [],
            },
            "channels": {
                "widget": {
                    "enabled": True,
                    "widget_id": widget_id,
                    "style": "bubble",
                    "theme_color": "#10B981",
                    "position": "bottom-right",
                    "bubble_text": "Chat with us!",
                    "header_text": data["name"],
                    "greeting_delay": 0,
                    "allowed_domains": [],
                },
                "whatsapp": {
                    "enabled": False,
                    "phone_number_id": None,
                    "waba_id": None,
                    "access_token_encrypted": None,
                    "webhook_verified": False,
                    "verify_token": whatsapp_verify_token,
                },
                "instagram": {
                    "enabled": False,
                    "ig_account_id": None,
                    "page_id": None,
                    "access_token_encrypted": None,
                },
            },
            "created_at": now,
            "updated_at": now,
        }

        result = await db.agents.insert_one(agent_doc)
        agent_doc["_id"] = result.inserted_id
        return objectid_to_str(agent_doc)

    @staticmethod
    async def get_agents(tenant_id: str) -> list:
        db = get_database()
        cursor = db.agents.find({"tenant_id": ObjectId(tenant_id)}).sort("created_at", -1)
        agents = []
        async for agent in cursor:
            agents.append(objectid_to_str(agent))
        return agents

    @staticmethod
    async def get_agent(agent_id: str, tenant_id: str) -> dict:
        db = get_database()
        agent = await db.agents.find_one({
            "_id": ObjectId(agent_id),
            "tenant_id": ObjectId(tenant_id),
        })
        return objectid_to_str(agent) if agent else None

    @staticmethod
    async def get_agent_by_id(agent_id: str) -> dict:
        db = get_database()
        agent = await db.agents.find_one({"_id": ObjectId(agent_id)})
        return objectid_to_str(agent) if agent else None

    @staticmethod
    async def get_agent_by_widget_id(widget_id: str) -> dict:
        db = get_database()
        agent = await db.agents.find_one({"channels.widget.widget_id": widget_id})
        return objectid_to_str(agent) if agent else None

    @staticmethod
    async def update_agent(agent_id: str, tenant_id: str, data: dict) -> dict:
        db = get_database()
        update_data = {k: v for k, v in data.items() if v is not None}
        update_data["updated_at"] = utc_now()

        result = await db.agents.find_one_and_update(
            {"_id": ObjectId(agent_id), "tenant_id": ObjectId(tenant_id)},
            {"$set": update_data},
            return_document=True,
        )
        return objectid_to_str(result) if result else None

    @staticmethod
    async def delete_agent(agent_id: str, tenant_id: str) -> bool:
        db = get_database()
        result = await db.agents.delete_one({
            "_id": ObjectId(agent_id),
            "tenant_id": ObjectId(tenant_id),
        })
        if result.deleted_count > 0:
            # Clean up related data
            await db.knowledge_items.delete_many({"agent_id": ObjectId(agent_id)})
            await db.knowledge_chunks.delete_many({"agent_id": ObjectId(agent_id)})
            await db.conversations.delete_many({"agent_id": ObjectId(agent_id)})
            return True
        return False

    @staticmethod
    async def update_agent_status(agent_id: str, tenant_id: str, status: str) -> dict:
        db = get_database()
        result = await db.agents.find_one_and_update(
            {"_id": ObjectId(agent_id), "tenant_id": ObjectId(tenant_id)},
            {"$set": {"status": status, "updated_at": utc_now()}},
            return_document=True,
        )
        return objectid_to_str(result) if result else None

    @staticmethod
    async def get_agent_stats(agent_id: str, tenant_id: str) -> dict:
        db = get_database()
        conversations = await db.conversations.count_documents({
            "agent_id": ObjectId(agent_id),
            "tenant_id": ObjectId(tenant_id),
        })
        knowledge_items = await db.knowledge_items.count_documents({
            "agent_id": ObjectId(agent_id),
            "tenant_id": ObjectId(tenant_id),
        })
        knowledge_chunks = await db.knowledge_chunks.count_documents({
            "agent_id": ObjectId(agent_id),
            "tenant_id": ObjectId(tenant_id),
        })
        return {
            "total_conversations": conversations,
            "total_knowledge_items": knowledge_items,
            "total_knowledge_chunks": knowledge_chunks,
        }
