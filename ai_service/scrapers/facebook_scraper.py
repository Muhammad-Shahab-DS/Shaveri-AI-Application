import httpx
from bs4 import BeautifulSoup


async def scrape_facebook_page(page_url: str) -> dict:
    """Scrape public Facebook page data."""
    try:
        # Use mobile version for simpler HTML
        if "facebook.com" in page_url:
            mobile_url = page_url.replace("www.facebook.com", "m.facebook.com")
        else:
            mobile_url = page_url

        async with httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X)",
            },
        ) as client:
            response = await client.get(mobile_url)

        soup = BeautifulSoup(response.text, "lxml")

        # Extract available public info
        text_parts = []

        # Page name / title
        title = soup.find("title")
        if title:
            text_parts.append(f"Page: {title.get_text(strip=True)}")

        # About / description
        about = soup.find("div", {"id": "pages_msite_body_contents"})
        if about:
            text_parts.append(f"About: {about.get_text(separator=' ', strip=True)}")

        # Posts text
        posts = soup.find_all("div", {"data-ft": True})
        for post in posts[:30]:
            post_text = post.get_text(separator=" ", strip=True)
            if post_text and len(post_text) > 20:
                text_parts.append(post_text)

        combined = "\n\n".join(text_parts)

        return {
            "text": combined,
            "word_count": len(combined.split()),
            "source": "facebook",
            "url": page_url,
        }
    except Exception as e:
        return {
            "text": "",
            "word_count": 0,
            "source": "facebook",
            "url": page_url,
            "error": str(e),
        }
