import math
from datetime import datetime, timezone
from bson import ObjectId


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def objectid_to_str(doc: dict) -> dict:
    """Convert ObjectId fields to strings for JSON serialization."""
    if doc is None:
        return None
    result = {}
    for key, value in doc.items():
        if isinstance(value, ObjectId):
            result[key] = str(value)
        elif isinstance(value, dict):
            result[key] = objectid_to_str(value)
        elif isinstance(value, list):
            result[key] = [
                objectid_to_str(item) if isinstance(item, dict) else
                str(item) if isinstance(item, ObjectId) else item
                for item in value
            ]
        elif isinstance(value, datetime):
            result[key] = value.isoformat()
        else:
            result[key] = value
    return result


def paginate(page: int, limit: int, total: int) -> dict:
    return {
        "page": page,
        "limit": limit,
        "total": total,
        "pages": math.ceil(total / limit) if limit > 0 else 0,
    }


def calculate_credits(model: str, input_tokens: int, output_tokens: int) -> int:
    from backend.utils.constants import CREDIT_COSTS

    costs = CREDIT_COSTS.get(model, CREDIT_COSTS["gemini-1.5-flash"])
    input_credits = math.ceil(input_tokens / 1000) * costs["input_per_1k_tokens"]
    output_credits = math.ceil(output_tokens / 1000) * costs["output_per_1k_tokens"]
    return input_credits + output_credits


def success_response(data=None, message="Success", pagination=None) -> dict:
    resp = {"success": True, "data": data, "message": message}
    if pagination:
        resp["pagination"] = pagination
    return resp


def error_response(code: str, message: str, message_ur: str = "") -> dict:
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "message_ur": message_ur,
        },
    }
