import httpx


async def scrape_instagram_profile(username: str) -> dict:
    """Scrape public Instagram profile data."""
    try:
        url = f"https://www.instagram.com/{username}/"

        async with httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X)",
            },
        ) as client:
            response = await client.get(url)

        text_parts = []
        text_parts.append(f"Instagram: @{username}")

        # Try to extract from page content
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(response.text, "lxml")

        # Meta description often has bio
        meta_desc = soup.find("meta", {"name": "description"})
        if meta_desc and meta_desc.get("content"):
            text_parts.append(f"Bio: {meta_desc['content']}")

        # OG description
        og_desc = soup.find("meta", {"property": "og:description"})
        if og_desc and og_desc.get("content"):
            text_parts.append(og_desc["content"])

        combined = "\n\n".join(text_parts)

        return {
            "text": combined,
            "word_count": len(combined.split()),
            "source": "instagram",
            "username": username,
        }
    except Exception as e:
        return {
            "text": "",
            "word_count": 0,
            "source": "instagram",
            "username": username,
            "error": str(e),
        }
