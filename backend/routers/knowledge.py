from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from backend.models.knowledge import (
    ScrapeRequest, FacebookScrapeRequest, InstagramScrapeRequest, ManualEntryRequest,
)
from backend.services.agent_service import AgentService
from backend.services.upload_service import upload_service
from backend.dependencies import get_current_tenant
from backend.utils.helpers import success_response, utc_now, objectid_to_str
from backend.database import get_database
from bson import ObjectId
from typing import List

router = APIRouter(prefix="/api/agents", tags=["Knowledge Base"])


@router.get("/{agent_id}/knowledge")
async def list_knowledge_items(agent_id: str,
                               current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    cursor = db.knowledge_items.find({
        "agent_id": ObjectId(agent_id),
        "tenant_id": ObjectId(current_user["sub"]),
    }).sort("created_at", -1)

    items = []
    async for item in cursor:
        items.append(objectid_to_str(item))
    return success_response(data=items)


@router.post("/{agent_id}/knowledge/scrape")
async def scrape_page(agent_id: str, data: ScrapeRequest,
                      current_user: dict = Depends(get_current_tenant)):
    """Handles both single page scrape and full site crawl based on 'mode' field."""
    agent = await AgentService.get_agent(agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    db = get_database()
    now = utc_now()

    if data.mode == "full":
        # Full site crawl
        job = {
            "tenant_id": ObjectId(current_user["sub"]),
            "agent_id": ObjectId(agent_id),
            "type": "full_website",
            "url": data.url,
            "status": "queued",
            "pages_scraped": 0,
            "pages_total": data.max_pages or 25,
            "items_created": 0,
            "error_message": None,
            "started_at": None,
            "completed_at": None,
            "created_at": now,
        }
        result = await db.scraping_jobs.insert_one(job)

        from backend.tasks.scraping_tasks import scrape_full_site_task
        scrape_full_site_task.delay(
            str(result.inserted_id), data.url, agent_id,
            current_user["sub"], data.max_pages or 25, [],
        )

        return success_response(
            data={"job_id": str(result.inserted_id)},
            message="Full site crawl started",
        )
    else:
        # Single page scrape
        item = {
            "tenant_id": ObjectId(current_user["sub"]),
            "agent_id": ObjectId(agent_id),
            "type": "website",
            "source_url": data.url,
            "source_label": data.url,
            "file_path": None,
            "file_name": None,
            "file_type": None,
            "raw_text": None,
            "status": "processing",
            "error_message": None,
            "chunks_count": 0,
            "created_at": now,
            "updated_at": now,
        }
        result = await db.knowledge_items.insert_one(item)
        item_id = str(result.inserted_id)

        job = {
            "tenant_id": ObjectId(current_user["sub"]),
            "agent_id": ObjectId(agent_id),
            "type": "single_page",
            "url": data.url,
            "status": "queued",
            "pages_scraped": 0,
            "pages_total": 1,
            "items_created": 0,
            "error_message": None,
            "started_at": None,
            "completed_at": None,
            "created_at": now,
        }
        job_result = await db.scraping_jobs.insert_one(job)

        from backend.tasks.scraping_tasks import scrape_single_page_task
        scrape_single_page_task.delay(
            str(job_result.inserted_id), data.url, agent_id,
            current_user["sub"], item_id,
        )

        return success_response(
            data={"job_id": str(job_result.inserted_id), "item_id": item_id},
            message="Scraping started",
        )


@router.post("/{agent_id}/knowledge/facebook")
async def scrape_facebook(agent_id: str, data: FacebookScrapeRequest,
                          current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    db = get_database()
    now = utc_now()

    job = {
        "tenant_id": ObjectId(current_user["sub"]),
        "agent_id": ObjectId(agent_id),
        "type": "facebook",
        "url": data.page_url,
        "status": "queued",
        "pages_scraped": 0,
        "pages_total": 1,
        "items_created": 0,
        "error_message": None,
        "started_at": None,
        "completed_at": None,
        "created_at": now,
    }
    result = await db.scraping_jobs.insert_one(job)

    from backend.tasks.scraping_tasks import scrape_facebook_task
    scrape_facebook_task.delay(
        str(result.inserted_id), data.page_url, agent_id, current_user["sub"],
    )

    return success_response(
        data={"job_id": str(result.inserted_id)},
        message="Facebook scraping started",
    )


@router.post("/{agent_id}/knowledge/instagram")
async def scrape_instagram(agent_id: str, data: InstagramScrapeRequest,
                           current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    db = get_database()
    now = utc_now()

    job = {
        "tenant_id": ObjectId(current_user["sub"]),
        "agent_id": ObjectId(agent_id),
        "type": "instagram",
        "url": f"https://instagram.com/{data.handle}",
        "status": "queued",
        "pages_scraped": 0,
        "pages_total": 1,
        "items_created": 0,
        "error_message": None,
        "started_at": None,
        "completed_at": None,
        "created_at": now,
    }
    result = await db.scraping_jobs.insert_one(job)

    from backend.tasks.scraping_tasks import scrape_instagram_task
    scrape_instagram_task.delay(
        str(result.inserted_id), data.handle, agent_id, current_user["sub"],
    )

    return success_response(
        data={"job_id": str(result.inserted_id)},
        message="Instagram scraping started",
    )


@router.post("/{agent_id}/knowledge/upload")
async def upload_files(agent_id: str,
                       files: List[UploadFile] = File(...),
                       current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    db = get_database()
    now = utc_now()
    created_items = []

    for file in files:
        try:
            file_info = await upload_service.save_file(file, current_user["sub"])

            item = {
                "tenant_id": ObjectId(current_user["sub"]),
                "agent_id": ObjectId(agent_id),
                "type": "file",
                "source_url": None,
                "source_label": file_info["file_name"],
                "file_path": file_info["file_path"],
                "file_name": file_info["file_name"],
                "file_type": file_info["file_type"],
                "raw_text": None,
                "status": "processing",
                "error_message": None,
                "chunks_count": 0,
                "created_at": now,
                "updated_at": now,
            }
            result = await db.knowledge_items.insert_one(item)

            from backend.tasks.embedding_tasks import process_file_task
            process_file_task.delay(
                str(result.inserted_id), file_info["file_path"],
                file_info["file_type"], agent_id, current_user["sub"],
            )

            created_items.append({
                "item_id": str(result.inserted_id),
                "file_name": file_info["file_name"],
                "status": "processing",
            })
        except ValueError as e:
            created_items.append({
                "file_name": file.filename,
                "status": "failed",
                "error": str(e),
            })

    return success_response(data=created_items, message="Files uploaded")


@router.post("/{agent_id}/knowledge/manual")
async def add_manual_entry(agent_id: str, data: ManualEntryRequest,
                           current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    db = get_database()
    now = utc_now()

    item = {
        "tenant_id": ObjectId(current_user["sub"]),
        "agent_id": ObjectId(agent_id),
        "type": "manual",
        "source_url": None,
        "source_label": data.title,
        "file_path": None,
        "file_name": None,
        "file_type": None,
        "raw_text": data.content,
        "status": "processing",
        "error_message": None,
        "chunks_count": 0,
        "created_at": now,
        "updated_at": now,
    }
    result = await db.knowledge_items.insert_one(item)

    from backend.tasks.embedding_tasks import process_text_task
    process_text_task.delay(
        str(result.inserted_id), data.content, data.title,
        agent_id, current_user["sub"],
    )

    return success_response(
        data={"item_id": str(result.inserted_id)},
        message="Manual entry added",
    )


@router.delete("/{agent_id}/knowledge/{item_id}")
async def delete_knowledge_item(agent_id: str, item_id: str,
                                current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    result = await db.knowledge_items.delete_one({
        "_id": ObjectId(item_id),
        "agent_id": ObjectId(agent_id),
        "tenant_id": ObjectId(current_user["sub"]),
    })
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Knowledge item not found")

    await db.knowledge_chunks.delete_many({"knowledge_item_id": ObjectId(item_id)})

    return success_response(message="Knowledge item deleted")


@router.post("/{agent_id}/knowledge/retrain")
async def retrain_agent(agent_id: str,
                        current_user: dict = Depends(get_current_tenant)):
    agent = await AgentService.get_agent(agent_id, current_user["sub"])
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    from backend.tasks.embedding_tasks import retrain_agent_task
    retrain_agent_task.delay(agent_id, current_user["sub"])

    return success_response(message="Retraining started")


@router.get("/{agent_id}/knowledge/jobs/{job_id}")
async def get_job_status(agent_id: str, job_id: str,
                         current_user: dict = Depends(get_current_tenant)):
    db = get_database()
    job = await db.scraping_jobs.find_one({
        "_id": ObjectId(job_id),
        "agent_id": ObjectId(agent_id),
        "tenant_id": ObjectId(current_user["sub"]),
    })
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return success_response(data=objectid_to_str(job))
