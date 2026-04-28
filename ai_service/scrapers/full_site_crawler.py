import ssl
import certifi
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import httpx
from ai_service.scrapers.web_scraper import scrape_single_page


async def crawl_website(root_url: str, max_pages: int = 25,
                        exclude_patterns: list = None) -> list:
    """BFS crawl a website and extract content from each page."""
    parsed_root = urlparse(root_url)
    base_domain = parsed_root.netloc
    exclude_patterns = exclude_patterns or []

    visited = set()
    queue = [root_url]
    results = []

    ssl_context = ssl.create_default_context(cafile=certifi.where())
    async with httpx.AsyncClient(
        timeout=30.0,
        follow_redirects=True,
        verify=ssl_context,
        headers={"User-Agent": "Mozilla/5.0 (compatible; ShaveriBot/1.0)"},
    ) as client:
        while queue and len(results) < max_pages:
            url = queue.pop(0)
            if url in visited:
                continue

            # Check exclude patterns
            skip = False
            for pattern in exclude_patterns:
                if pattern.strip("*") in url:
                    skip = True
                    break
            if skip:
                continue

            visited.add(url)

            try:
                response = await client.get(url)
                if response.status_code != 200:
                    continue
                if "text/html" not in response.headers.get("content-type", ""):
                    continue

                soup = BeautifulSoup(response.text, "lxml")

                # Extract links for BFS
                for link in soup.find_all("a", href=True):
                    href = link["href"]
                    full_url = urljoin(url, href)
                    parsed = urlparse(full_url)

                    # Only follow same-domain links
                    if parsed.netloc == base_domain and full_url not in visited:
                        # Strip fragments
                        clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
                        if parsed.query:
                            clean_url += f"?{parsed.query}"
                        if clean_url not in visited:
                            queue.append(clean_url)

                # Extract content
                for tag in soup(["script", "style", "nav", "footer", "header",
                                 "aside", "iframe", "noscript", "form"]):
                    tag.decompose()

                main = (
                    soup.find("main") or soup.find("article")
                    or soup.find(id="content") or soup.find("body")
                )
                text = main.get_text(separator="\n", strip=True) if main else ""
                lines = [l.strip() for l in text.splitlines() if l.strip()]
                clean_text = "\n".join(lines)

                title = soup.find("title")
                title_text = title.get_text(strip=True) if title else url

                if clean_text and len(clean_text) > 50:
                    results.append({
                        "url": url,
                        "title": title_text,
                        "text": clean_text,
                        "word_count": len(clean_text.split()),
                    })

            except Exception:
                continue

    return results
