from pydantic import BaseModel, Field
from typing import Optional, List


class ScrapeRequest(BaseModel):
    """Unified scrape request - handles both single page and full site."""
    url: str = Field(..., min_length=10)
    mode: str = Field(default="single", pattern="^(single|full)$")
    max_pages: Optional[int] = Field(default=25, ge=1, le=100)


class SinglePageScrapeRequest(BaseModel):
    url: str = Field(..., min_length=10)
    label: Optional[str] = None


class FullSiteScrapeRequest(BaseModel):
    url: str = Field(..., min_length=10)
    max_pages: int = Field(default=25, ge=1, le=100)
    exclude_patterns: Optional[List[str]] = []


class FacebookScrapeRequest(BaseModel):
    page_url: str = Field(..., min_length=5)


class InstagramScrapeRequest(BaseModel):
    handle: str = Field(..., min_length=1, max_length=100)


class ManualEntryRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=10)


class KnowledgeItemResponse(BaseModel):
    id: str
    tenant_id: str
    agent_id: str
    type: str
    source_url: Optional[str] = None
    source_label: Optional[str] = None
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    status: str
    error_message: Optional[str] = None
    chunks_count: int = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ScrapingJobResponse(BaseModel):
    id: str
    tenant_id: str
    agent_id: str
    type: str
    url: str
    status: str
    pages_scraped: int = 0
    pages_total: int = 0
    items_created: int = 0
    error_message: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
