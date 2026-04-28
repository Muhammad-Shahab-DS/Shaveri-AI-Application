from datetime import datetime, timezone
from bson import ObjectId
from backend.tasks.celery_app import celery_app
from backend.config import settings
import httpx


def get_sync_db():
    """Get synchronous MongoDB connection for Celery tasks."""
    import certifi
    from pymongo import MongoClient
    client = MongoClient(settings.MONGODB_URL, tlsCAFile=certifi.where())
    return client[settings.MONGODB_DB_NAME]


def call_ai_service(endpoint: str, data: dict) -> dict:
    """Synchronous HTTP call to AI service."""
    with httpx.Client(timeout=300.0) as client:
        response = client.post(
            f"{settings.AI_SERVICE_URL}{endpoint}",
            json=data,
            headers={"X-Service-Secret": settings.AI_SERVICE_SECRET},
        )
        response.raise_for_status()
        return response.json()


@celery_app.task(bind=True, max_retries=2)
def scrape_single_page_task(self, job_id, url, agent_id, tenant_id, item_id):
    """Scrape a single web page and process it."""
    db = get_sync_db()
    now = datetime.now(timezone.utc)

    try:
        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"status": "running", "started_at": now}},
        )

        # Call AI service to scrape
        result = call_ai_service("/ai/scrape/web", {"url": url, "scrape_type": "single"})
        text = result.get("text", "")

        if not text:
            raise Exception(result.get("error", "No content extracted"))

        # Update knowledge item
        db.knowledge_items.update_one(
            {"_id": ObjectId(item_id)},
            {"$set": {"raw_text": text, "status": "embedding", "updated_at": now}},
        )

        # Embed the text
        _embed_text(db, item_id, text, url, agent_id, tenant_id)

        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {
                "status": "completed",
                "pages_scraped": 1,
                "items_created": 1,
                "completed_at": datetime.now(timezone.utc),
            }},
        )

    except Exception as e:
        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"status": "failed", "error_message": str(e)}},
        )
        db.knowledge_items.update_one(
            {"_id": ObjectId(item_id)},
            {"$set": {"status": "failed", "error_message": str(e)}},
        )


@celery_app.task(bind=True, max_retries=1)
def scrape_full_site_task(self, job_id, url, agent_id, tenant_id, max_pages, exclude_patterns):
    """Crawl an entire website."""
    db = get_sync_db()
    now = datetime.now(timezone.utc)

    try:
        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"status": "running", "started_at": now}},
        )

        # Call AI service to crawl site
        crawl_result = call_ai_service("/ai/scrape/web", {
            "url": url,
            "scrape_type": "full",
            "options": {"max_pages": max_pages, "exclude_patterns": exclude_patterns},
        })
        results = crawl_result.get("pages", [])

        items_created = 0
        for page in results:
            page_text = page.get("text", "")
            if not page_text:
                continue

            # Create knowledge item for each page
            item = {
                "tenant_id": ObjectId(tenant_id),
                "agent_id": ObjectId(agent_id),
                "type": "website",
                "source_url": page["url"],
                "source_label": page.get("title", page["url"]),
                "raw_text": page_text,
                "status": "embedding",
                "chunks_count": 0,
                "created_at": now,
                "updated_at": now,
            }
            result = db.knowledge_items.insert_one(item)

            _embed_text(db, str(result.inserted_id), page_text,
                        page.get("title", page["url"]), agent_id, tenant_id)
            items_created += 1

            # Update progress
            db.scraping_jobs.update_one(
                {"_id": ObjectId(job_id)},
                {"$set": {
                    "pages_scraped": items_created,
                    "items_created": items_created,
                }},
            )

        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {
                "status": "completed",
                "completed_at": datetime.now(timezone.utc),
            }},
        )

    except Exception as e:
        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"status": "failed", "error_message": str(e)}},
        )


@celery_app.task(bind=True)
def scrape_facebook_task(self, job_id, page_url, agent_id, tenant_id):
    """Scrape Facebook page."""
    db = get_sync_db()
    now = datetime.now(timezone.utc)

    try:
        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"status": "running", "started_at": now}},
        )

        result = call_ai_service("/ai/scrape/facebook", {"page_url": page_url})
        text = result.get("text", "")

        if text:
            item = {
                "tenant_id": ObjectId(tenant_id),
                "agent_id": ObjectId(agent_id),
                "type": "facebook",
                "source_url": page_url,
                "source_label": f"Facebook - {page_url}",
                "raw_text": text,
                "status": "embedding",
                "chunks_count": 0,
                "created_at": now,
                "updated_at": now,
            }
            r = db.knowledge_items.insert_one(item)
            _embed_text(db, str(r.inserted_id), text, "Facebook Page", agent_id, tenant_id)

        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {
                "status": "completed",
                "pages_scraped": 1,
                "items_created": 1,
                "completed_at": datetime.now(timezone.utc),
            }},
        )

    except Exception as e:
        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"status": "failed", "error_message": str(e)}},
        )


@celery_app.task(bind=True)
def scrape_instagram_task(self, job_id, username, agent_id, tenant_id):
    """Scrape Instagram profile."""
    db = get_sync_db()
    now = datetime.now(timezone.utc)

    try:
        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"status": "running", "started_at": now}},
        )

        result = call_ai_service("/ai/scrape/instagram", {"username": username})
        text = result.get("text", "")

        if text:
            item = {
                "tenant_id": ObjectId(tenant_id),
                "agent_id": ObjectId(agent_id),
                "type": "instagram",
                "source_url": f"https://instagram.com/{username}",
                "source_label": f"Instagram - @{username}",
                "raw_text": text,
                "status": "embedding",
                "chunks_count": 0,
                "created_at": now,
                "updated_at": now,
            }
            r = db.knowledge_items.insert_one(item)
            _embed_text(db, str(r.inserted_id), text, f"Instagram @{username}", agent_id, tenant_id)

        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {
                "status": "completed",
                "pages_scraped": 1,
                "items_created": 1,
                "completed_at": datetime.now(timezone.utc),
            }},
        )

    except Exception as e:
        db.scraping_jobs.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"status": "failed", "error_message": str(e)}},
        )


@celery_app.task(bind=True)
def process_whatsapp_message(self, agent_id, customer_phone, message, message_id):
    """Process incoming WhatsApp message and send reply."""
    db = get_sync_db()
    now = datetime.now(timezone.utc)

    agent = db.agents.find_one({"_id": ObjectId(agent_id)})
    if not agent or agent.get("status") != "active":
        return

    tenant_id = str(agent["tenant_id"])

    # Get or create conversation
    conversation = db.conversations.find_one({
        "agent_id": ObjectId(agent_id),
        "customer_id": customer_phone,
        "channel": "whatsapp",
        "status": "active",
    })

    if not conversation:
        conversation = {
            "tenant_id": ObjectId(tenant_id),
            "agent_id": ObjectId(agent_id),
            "channel": "whatsapp",
            "customer_id": customer_phone,
            "status": "active",
            "messages": [],
            "total_messages": 0,
            "total_tokens": 0,
            "total_credits_used": 0,
            "started_at": now,
            "last_message_at": now,
        }
        result = db.conversations.insert_one(conversation)
        conversation["_id"] = result.inserted_id

    # Build history
    recent = conversation.get("messages", [])[-10:]
    history = [{"role": m["role"], "content": m["content"]} for m in recent]

    # Call AI
    ai_result = call_ai_service("/ai/chat", {
        "agent_id": agent_id,
        "tenant_id": tenant_id,
        "message": message,
        "conversation_history": history,
        "channel": "whatsapp",
    })

    response_text = ai_result.get("response", agent.get("persona", {}).get("fallback_message", ""))
    credits_used = ai_result.get("credits_used", 0)
    tokens_used = ai_result.get("tokens_used", 0)

    # Store messages
    user_msg = {"role": "user", "content": message, "timestamp": now.isoformat()}
    bot_msg = {"role": "assistant", "content": response_text, "tokens_used": tokens_used,
               "credits_deducted": credits_used, "timestamp": now.isoformat()}

    db.conversations.update_one(
        {"_id": conversation["_id"]},
        {
            "$push": {"messages": {"$each": [user_msg, bot_msg]}},
            "$inc": {"total_messages": 2, "total_tokens": tokens_used, "total_credits_used": credits_used},
            "$set": {"last_message_at": now},
        },
    )

    # Send WhatsApp reply
    wa_config = agent.get("channels", {}).get("whatsapp", {})
    if wa_config.get("phone_number_id") and wa_config.get("access_token_encrypted"):
        with httpx.Client(timeout=30.0) as client:
            client.post(
                f"https://graph.facebook.com/{settings.META_API_VERSION}/{wa_config['phone_number_id']}/messages",
                json={
                    "messaging_product": "whatsapp",
                    "to": customer_phone,
                    "type": "text",
                    "text": {"body": response_text},
                },
                headers={"Authorization": f"Bearer {wa_config['access_token_encrypted']}"},
            )

    # Deduct credits
    if credits_used > 0:
        db.tenants.update_one(
            {"_id": ObjectId(tenant_id), "credits.balance": {"$gte": credits_used}},
            {"$inc": {"credits.balance": -credits_used, "credits.total_used": credits_used}},
        )


@celery_app.task(bind=True)
def process_instagram_message(self, agent_id, sender_id, message):
    """Process incoming Instagram DM and send reply."""
    db = get_sync_db()
    now = datetime.now(timezone.utc)

    agent = db.agents.find_one({"_id": ObjectId(agent_id)})
    if not agent or agent.get("status") != "active":
        return

    tenant_id = str(agent["tenant_id"])

    conversation = db.conversations.find_one({
        "agent_id": ObjectId(agent_id),
        "customer_id": sender_id,
        "channel": "instagram",
        "status": "active",
    })

    if not conversation:
        conversation = {
            "tenant_id": ObjectId(tenant_id),
            "agent_id": ObjectId(agent_id),
            "channel": "instagram",
            "customer_id": sender_id,
            "status": "active",
            "messages": [],
            "total_messages": 0,
            "total_tokens": 0,
            "total_credits_used": 0,
            "started_at": now,
            "last_message_at": now,
        }
        result = db.conversations.insert_one(conversation)
        conversation["_id"] = result.inserted_id

    recent = conversation.get("messages", [])[-10:]
    history = [{"role": m["role"], "content": m["content"]} for m in recent]

    ai_result = call_ai_service("/ai/chat", {
        "agent_id": agent_id,
        "tenant_id": tenant_id,
        "message": message,
        "conversation_history": history,
        "channel": "instagram",
    })

    response_text = ai_result.get("response", "")
    credits_used = ai_result.get("credits_used", 0)
    tokens_used = ai_result.get("tokens_used", 0)

    user_msg = {"role": "user", "content": message, "timestamp": now.isoformat()}
    bot_msg = {"role": "assistant", "content": response_text, "tokens_used": tokens_used,
               "credits_deducted": credits_used, "timestamp": now.isoformat()}

    db.conversations.update_one(
        {"_id": conversation["_id"]},
        {
            "$push": {"messages": {"$each": [user_msg, bot_msg]}},
            "$inc": {"total_messages": 2, "total_tokens": tokens_used, "total_credits_used": credits_used},
            "$set": {"last_message_at": now},
        },
    )

    # Send Instagram reply
    ig_config = agent.get("channels", {}).get("instagram", {})
    if ig_config.get("access_token_encrypted"):
        with httpx.Client(timeout=30.0) as client:
            client.post(
                f"https://graph.facebook.com/{settings.META_API_VERSION}/me/messages",
                json={
                    "recipient": {"id": sender_id},
                    "message": {"text": response_text},
                },
                headers={"Authorization": f"Bearer {ig_config['access_token_encrypted']}"},
            )

    if credits_used > 0:
        db.tenants.update_one(
            {"_id": ObjectId(tenant_id), "credits.balance": {"$gte": credits_used}},
            {"$inc": {"credits.balance": -credits_used, "credits.total_used": credits_used}},
        )


def _chunk_text_simple(text, chunk_size=500, overlap=50):
    """Simple text chunker for Celery tasks (avoids ai_service import)."""
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk_words = words[i:i + chunk_size]
        chunk_text = " ".join(chunk_words)
        chunks.append({"text": chunk_text, "index": len(chunks)})
        i += chunk_size - overlap
    return chunks


def _embed_text(db, item_id, text, source_label, agent_id, tenant_id):
    """Helper to chunk, embed, and store text."""
    chunks = _chunk_text_simple(text, chunk_size=500, overlap=50)
    if not chunks:
        db.knowledge_items.update_one(
            {"_id": ObjectId(item_id)},
            {"$set": {"status": "ready", "chunks_count": 0}},
        )
        return

    # Embed in batches
    batch_size = 100
    all_embedded = []

    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        texts = [c["text"] for c in batch]

        result = call_ai_service("/ai/embed", {
            "texts": texts,
            "agent_id": agent_id,
            "tenant_id": tenant_id,
        })
        embeddings = result.get("embeddings", [])

        for j, chunk in enumerate(batch):
            if j < len(embeddings):
                all_embedded.append({
                    "tenant_id": ObjectId(tenant_id),
                    "agent_id": ObjectId(agent_id),
                    "knowledge_item_id": ObjectId(item_id),
                    "chunk_index": i + j,
                    "text": chunk["text"],
                    "embedding": embeddings[j],
                    "metadata": {"source_label": source_label},
                    "created_at": datetime.now(timezone.utc),
                })

    if all_embedded:
        db.knowledge_chunks.insert_many(all_embedded)

    db.knowledge_items.update_one(
        {"_id": ObjectId(item_id)},
        {"$set": {"status": "ready", "chunks_count": len(all_embedded)}},
    )

    # Update agent knowledge base stats
    total_chunks = db.knowledge_chunks.count_documents({"agent_id": ObjectId(agent_id)})
    db.agents.update_one(
        {"_id": ObjectId(agent_id)},
        {"$set": {
            "knowledge_base.total_chunks": total_chunks,
            "knowledge_base.last_updated": datetime.now(timezone.utc),
        }},
    )
