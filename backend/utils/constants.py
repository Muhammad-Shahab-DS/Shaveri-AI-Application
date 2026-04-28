BUSINESS_TYPES = [
    "restaurant", "hotel", "school", "tailor", "clinic",
    "pharmacy", "salon", "gym", "real_estate", "retail_shop",
    "travel_agency", "bakery", "catering", "auto_workshop", "other"
]

SUPPORTED_FILE_TYPES = ["pdf", "docx", "doc", "txt", "xlsx", "xls", "csv", "jpg", "png"]

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10MB

CREDIT_COSTS = {
    "gemini-2.0-flash": {
        "input_per_1k_tokens": 1,
        "output_per_1k_tokens": 2,
    },
    "gemini-1.5-flash": {
        "input_per_1k_tokens": 1,
        "output_per_1k_tokens": 2,
    },
    "gemini-1.5-pro": {
        "input_per_1k_tokens": 5,
        "output_per_1k_tokens": 10,
    },
    "gpt-4o-mini": {
        "input_per_1k_tokens": 3,
        "output_per_1k_tokens": 6,
    },
    "gpt-4o": {
        "input_per_1k_tokens": 15,
        "output_per_1k_tokens": 30,
    },
    "llama-3.3-70b-versatile": {
        "input_per_1k_tokens": 2,
        "output_per_1k_tokens": 3,
    },
    "llama-3.1-8b-instant": {
        "input_per_1k_tokens": 1,
        "output_per_1k_tokens": 1,
    },
    "gemma2-9b-it": {
        "input_per_1k_tokens": 1,
        "output_per_1k_tokens": 1,
    },
    "mixtral-8x7b-32768": {
        "input_per_1k_tokens": 1,
        "output_per_1k_tokens": 1,
    },
    "llama-3.3-70b-specdec": {
        "input_per_1k_tokens": 2,
        "output_per_1k_tokens": 3,
    },
}

AGENT_TONES = ["friendly", "professional", "formal"]

LANGUAGE_MODES = ["auto", "urdu", "english", "roman_urdu"]

CHANNELS = ["whatsapp", "instagram", "widget"]

PLAN_FEATURES_DEFAULT = {
    "starter": {
        "max_agents": 1,
        "max_knowledge_items": 100,
        "max_messages_per_month": 500,
        "channels": ["widget"],
        "scraping": True,
        "file_upload": True,
        "whatsapp": False,
        "instagram": False,
        "priority_support": False,
        "included_credits": 1000,
    },
    "pro": {
        "max_agents": 3,
        "max_knowledge_items": 500,
        "max_messages_per_month": 2000,
        "channels": ["widget", "whatsapp", "instagram"],
        "scraping": True,
        "file_upload": True,
        "whatsapp": True,
        "instagram": True,
        "priority_support": False,
        "included_credits": 3000,
    },
    "business": {
        "max_agents": 10,
        "max_knowledge_items": -1,  # unlimited
        "max_messages_per_month": -1,
        "channels": ["widget", "whatsapp", "instagram"],
        "scraping": True,
        "file_upload": True,
        "whatsapp": True,
        "instagram": True,
        "priority_support": True,
        "included_credits": 8000,
    },
}
