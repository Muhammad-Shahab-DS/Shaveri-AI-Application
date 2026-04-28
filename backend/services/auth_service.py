from datetime import datetime, timedelta, timezone
from typing import Optional
import bcrypt
from jose import JWTError, jwt
from bson import ObjectId
from backend.config import settings
from backend.database import get_database
from backend.utils.helpers import utc_now, objectid_to_str

ACCESS_TOKEN_EXPIRE_HOURS = 24
REFRESH_TOKEN_EXPIRE_DAYS = 7


class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))

    @staticmethod
    def create_access_token(data: dict) -> str:
        to_encode = data.copy()
        expire = utc_now() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
        to_encode.update({"exp": expire, "type": "access"})
        return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")

    @staticmethod
    def create_refresh_token(data: dict) -> str:
        to_encode = data.copy()
        expire = utc_now() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode.update({"exp": expire, "type": "refresh"})
        return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")

    @staticmethod
    def verify_token(token: str) -> Optional[dict]:
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            return payload
        except JWTError:
            return None

    @staticmethod
    async def register_tenant(data: dict) -> dict:
        db = get_database()

        existing = await db.tenants.find_one({"email": data["email"]})
        if existing:
            return None

        now = utc_now()
        tenant_doc = {
            "business_name": data["business_name"],
            "business_type": data["business_type"],
            "owner_name": data["owner_name"],
            "email": data["email"],
            "password_hash": AuthService.hash_password(data["password"]),
            "phone": data["phone"],
            "city": data["city"],
            "logo_url": None,
            "preferred_language": "en",
            "status": "active",
            "role": "tenant",
            "subscription": {
                "plan": "free",
                "status": "active",
                "started_at": now,
                "expires_at": None,
                "limits": {
                    "max_agents": 1,
                    "max_knowledge_items": 10,
                    "max_conversations_per_month": 100,
                    "channels": ["widget"],
                },
            },
            "api_keys": {
                "gemini_key": None,
                "openai_key": None,
                "groq_key": None,
            },
            "created_at": now,
            "updated_at": now,
        }

        result = await db.tenants.insert_one(tenant_doc)
        tenant_doc["_id"] = result.inserted_id
        return tenant_doc

    @staticmethod
    async def authenticate_tenant(email: str, password: str) -> Optional[dict]:
        db = get_database()
        tenant = await db.tenants.find_one({"email": email})
        if not tenant:
            # Check super admin users collection
            user = await db.users.find_one({"email": email})
            if user and AuthService.verify_password(password, user["password_hash"]):
                return user
            return None
        if not AuthService.verify_password(password, tenant["password_hash"]):
            return None
        return tenant

    @staticmethod
    def create_tokens(user_doc: dict) -> dict:
        role = user_doc.get("role", "tenant")
        token_data = {
            "sub": str(user_doc["_id"]),
            "email": user_doc["email"],
            "role": role,
        }
        if role == "tenant":
            plan = user_doc.get("subscription", {})
            token_data["plan"] = plan.get("plan_name", "none") if plan else "none"

        return {
            "access_token": AuthService.create_access_token(token_data),
            "refresh_token": AuthService.create_refresh_token(token_data),
        }

    @staticmethod
    def mask_key(key: str) -> str:
        """Show only last 4 chars of an API key."""
        if not key:
            return None
        return "••••••••" + key[-4:]

    @staticmethod
    def format_tenant_response(tenant_doc: dict) -> dict:
        api_keys = tenant_doc.get("api_keys", {})
        masked_keys = {
            "gemini_key": AuthService.mask_key(api_keys.get("gemini_key")),
            "openai_key": AuthService.mask_key(api_keys.get("openai_key")),
            "groq_key": AuthService.mask_key(api_keys.get("groq_key")),
        }

        return {
            "id": str(tenant_doc["_id"]),
            "business_name": tenant_doc.get("business_name", ""),
            "owner_name": tenant_doc.get("owner_name", tenant_doc.get("name", "")),
            "email": tenant_doc["email"],
            "phone": tenant_doc.get("phone", ""),
            "city": tenant_doc.get("city", ""),
            "business_type": tenant_doc.get("business_type", ""),
            "preferred_language": tenant_doc.get("preferred_language", "en"),
            "status": tenant_doc.get("status", "active"),
            "role": tenant_doc.get("role", "tenant"),
            "subscription": tenant_doc.get("subscription"),
            "api_keys": masked_keys,
            "created_at": tenant_doc.get("created_at", "").isoformat()
            if tenant_doc.get("created_at")
            else None,
        }
