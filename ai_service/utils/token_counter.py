def estimate_tokens(text: str) -> int:
    """Rough token estimation (1 token ≈ 4 chars for English, 2 chars for Urdu)."""
    if not text:
        return 0

    # Check for Urdu content
    urdu_chars = sum(1 for c in text if "\u0600" <= c <= "\u06ff")
    total_chars = len(text)

    if urdu_chars > total_chars * 0.3:
        return max(1, total_chars // 2)
    else:
        return max(1, total_chars // 4)
