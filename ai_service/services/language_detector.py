ROMAN_URDU_WORDS = {
    "kya", "hai", "aap", "main", "nahi", "haan", "ji", "bhai", "yaar",
    "theek", "shukriya", "meherbani", "chahiye", "milega", "kitna",
    "kahan", "kyun", "kaise", "kaisa", "accha", "bohat", "bohot",
    "mujhe", "humein", "unhe", "acha", "bilkul", "zaroor", "lekin",
    "aur", "magar", "toh", "phir", "abhi", "kal", "aaj", "parso",
    "khana", "pani", "ghar", "dukan", "paisa", "wala", "wali",
    "karein", "karo", "batao", "dikhao", "bhejo", "lao", "jao",
    "aao", "suno", "dekho", "samjho", "poochna", "poocho",
    "assalam", "walaikum", "allah", "inshallah", "mashallah",
    "menu", "order", "booking", "reserve", "delivery", "price",
}


def detect_language(text: str) -> str:
    """Detect if text is Urdu, Roman Urdu, or English."""
    # Check for Urdu Unicode range (0x0600-0x06FF)
    urdu_chars = sum(1 for c in text if "\u0600" <= c <= "\u06ff")
    if urdu_chars > len(text) * 0.3:
        return "urdu"

    # Roman Urdu heuristics
    words = text.lower().split()
    if not words:
        return "english"

    matches = sum(1 for w in words if w in ROMAN_URDU_WORDS)
    if matches >= 2 or matches / len(words) > 0.3:
        return "roman_urdu"

    return "english"
