from datetime import datetime, timezone
from bson import ObjectId
from backend.tasks.celery_app import celery_app
from backend.tasks.scraping_tasks import get_sync_db, call_ai_service, _embed_text


@celery_app.task(bind=True, max_retries=2)
def process_file_task(self, item_id, file_path, file_type, agent_id, tenant_id):
    """Parse uploaded file, extract text, chunk, and embed."""
    db = get_sync_db()

    try:
        # Call AI service to parse file
        result = call_ai_service("/ai/parse/file", {
            "file_path": file_path,
            "file_type": file_type,
        })

        text = result.get("text", "")
        if not text:
            raise Exception(result.get("error", "No text extracted"))

        db.knowledge_items.update_one(
            {"_id": ObjectId(item_id)},
            {"$set": {"raw_text": text, "status": "embedding"}},
        )

        # Embed
        source_label = f"File: {file_path.split('/')[-1]}"
        _embed_text(db, item_id, text, source_label, agent_id, tenant_id)

    except Exception as e:
        db.knowledge_items.update_one(
            {"_id": ObjectId(item_id)},
            {"$set": {"status": "failed", "error_message": str(e)}},
        )


@celery_app.task(bind=True)
def process_text_task(self, item_id, text, label, agent_id, tenant_id):
    """Process manual text entry: chunk and embed."""
    db = get_sync_db()

    try:
        _embed_text(db, item_id, text, label, agent_id, tenant_id)
    except Exception as e:
        db.knowledge_items.update_one(
            {"_id": ObjectId(item_id)},
            {"$set": {"status": "failed", "error_message": str(e)}},
        )


@celery_app.task(bind=True)
def retrain_agent_task(self, agent_id, tenant_id):
    """Re-embed all knowledge items for an agent."""
    db = get_sync_db()

    # Delete existing chunks
    db.knowledge_chunks.delete_many({"agent_id": ObjectId(agent_id)})

    # Re-process all items
    items = list(db.knowledge_items.find({
        "agent_id": ObjectId(agent_id),
        "tenant_id": ObjectId(tenant_id),
    }))

    for item in items:
        text = item.get("raw_text", "")
        if not text:
            continue

        source_label = item.get("source_label", "Unknown")
        try:
            _embed_text(db, str(item["_id"]), text, source_label, agent_id, tenant_id)
        except Exception as e:
            db.knowledge_items.update_one(
                {"_id": item["_id"]},
                {"$set": {"status": "failed", "error_message": str(e)}},
            )
