import ssl
import certifi
from bs4 import BeautifulSoup
import httpx


async def scrape_single_page(url: str) -> dict:
    """Scrape a single web page and extract main content."""
    try:
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        async with httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            verify=ssl_context,
            headers={"User-Agent": "Mozilla/5.0 (compatible; ShaveriBot/1.0)"},
        ) as client:
            response = await client.get(url)
            response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        # Remove non-content elements
        for tag in soup(["script", "style", "nav", "footer", "header",
                         "aside", "iframe", "noscript", "form"]):
            tag.decompose()

        # Try to find main content area
        main = (
            soup.find("main")
            or soup.find("article")
            or soup.find(id="content")
            or soup.find(class_="content")
            or soup.find("body")
        )

        text = main.get_text(separator="\n", strip=True) if main else ""

        # Clean up whitespace
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        clean_text = "\n".join(lines)

        # Get title
        title = soup.find("title")
        title_text = title.get_text(strip=True) if title else url

        return {
            "text": clean_text,
            "title": title_text,
            "word_count": len(clean_text.split()),
            "url": url,
            "pages_scraped": 1,
        }
    except Exception as e:
        return {
            "text": "",
            "title": "",
            "word_count": 0,
            "url": url,
            "pages_scraped": 0,
            "error": str(e),
        }
