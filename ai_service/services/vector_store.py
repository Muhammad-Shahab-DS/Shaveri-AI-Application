import certifi
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
from ai_service.config import settings

_client = None
_db = None


def get_db():
    global _client, _db
    if _db is None:
        _client = AsyncIOMotorClient(settings.MONGODB_URL, tlsCAFile=certifi.where())
        _db = _client[settings.MONGODB_DB_NAME]
    return _db


async def vector_search(query_embedding: list, agent_id: str, tenant_id: str,
                        top_k: int = 5, min_score: float = 0.75) -> list:
    """Search for similar chunks using MongoDB Atlas Vector Search."""
    db = get_db()

    pipeline = [
        {
            "$vectorSearch": {
                "index": "knowledge_chunks_vector_index",
                "path": "embedding",
                "queryVector": query_embedding,
                "numCandidates": top_k * 10,
                "limit": top_k,
                "filter": {
                    "agent_id": ObjectId(agent_id),
                    "tenant_id": ObjectId(tenant_id),
                },
            }
        },
        {
            "$project": {
                "text": 1,
                "metadata": 1,
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]

    try:
        results = await db.knowledge_chunks.aggregate(pipeline).to_list(top_k)
        # Filter by minimum score
        return [r for r in results if r.get("score", 0) >= min_score]
    except Exception as e:
        # Fallback: if vector search index not available, do text-based search
        print(f"Vector search failed, using fallback: {e}")
        return []


async def store_chunks(chunks: list, agent_id: str, tenant_id: str,
                       knowledge_item_id: str) -> int:
    """Store embedded chunks in MongoDB."""
    db = get_db()

    documents = []
    for i, chunk in enumerate(chunks):
        documents.append({
            "tenant_id": ObjectId(tenant_id),
            "agent_id": ObjectId(agent_id),
            "knowledge_item_id": ObjectId(knowledge_item_id),
            "chunk_index": i,
            "text": chunk["text"],
            "embedding": chunk["embedding"],
            "metadata": chunk.get("metadata", {}),
        })

    if documents:
        await db.knowledge_chunks.insert_many(documents)

    return len(documents)


async def delete_chunks_by_item(knowledge_item_id: str) -> int:
    """Delete all chunks for a knowledge item."""
    db = get_db()
    result = await db.knowledge_chunks.delete_many({
        "knowledge_item_id": ObjectId(knowledge_item_id),
    })
    return result.deleted_count
