import re


def clean_html(text: str) -> str:
    """Remove HTML tags and clean up text."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"&#\d+;", "", text)
    return text.strip()


def normalize_whitespace(text: str) -> str:
    """Normalize whitespace in text."""
    text = re.sub(r"\t", " ", text)
    text = re.sub(r" +", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_text(text: str) -> str:
    """Full text cleaning pipeline."""
    text = clean_html(text)
    text = normalize_whitespace(text)
    return text
