from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, List
from ai_service.scrapers.web_scraper import scrape_single_page
from ai_service.scrapers.full_site_crawler import crawl_website
from ai_service.scrapers.facebook_scraper import scrape_facebook_page
from ai_service.scrapers.instagram_scraper import scrape_instagram_profile
from ai_service.scrapers.file_parser import parse_file

router = APIRouter(prefix="/ai", tags=["AI Scraping"])


class WebScrapeRequest(BaseModel):
    url: str
    scrape_type: str = "single"
    options: dict = {}


class FacebookScrapeRequest(BaseModel):
    page_url: str


class InstagramScrapeRequest(BaseModel):
    username: str


class FileParseRequest(BaseModel):
    file_path: str
    file_type: str


@router.post("/scrape/web")
async def scrape_web(data: WebScrapeRequest):
    if data.scrape_type == "full":
        max_pages = data.options.get("max_pages", 25)
        exclude = data.options.get("exclude_patterns", [])
        pages = await crawl_website(data.url, max_pages, exclude)
        return {"pages": pages}
    else:
        result = await scrape_single_page(data.url)
        return result


@router.post("/scrape/facebook")
async def scrape_facebook(data: FacebookScrapeRequest):
    result = await scrape_facebook_page(data.page_url)
    return result


@router.post("/scrape/instagram")
async def scrape_instagram(data: InstagramScrapeRequest):
    result = await scrape_instagram_profile(data.username)
    return result


@router.post("/parse/file")
async def parse_file_endpoint(data: FileParseRequest):
    result = await parse_file(data.file_path, data.file_type)
    return result
