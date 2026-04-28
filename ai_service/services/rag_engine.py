from ai_service.services.gemini_client import GeminiClient
from ai_service.services.openai_client import OpenAIClient
from ai_service.services.groq_client import GroqClient
from ai_service.services.vector_store import vector_search
from ai_service.services.language_detector import detect_language
from ai_service.services.prompt_builder import build_system_prompt
from ai_service.utils.token_counter import estimate_tokens
from ai_service.config import settings

# Credit costs per 1K tokens
CREDIT_COSTS = {
    "gemini-2.0-flash": {"input_per_1k_tokens": 1, "output_per_1k_tokens": 2},
    "gemini-1.5-flash": {"input_per_1k_tokens": 1, "output_per_1k_tokens": 2},
    "gemini-1.5-pro": {"input_per_1k_tokens": 5, "output_per_1k_tokens": 10},
    "gpt-4o-mini": {"input_per_1k_tokens": 3, "output_per_1k_tokens": 6},
    "gpt-4o": {"input_per_1k_tokens": 15, "output_per_1k_tokens": 30},
    "llama-3.3-70b-versatile": {"input_per_1k_tokens": 2, "output_per_1k_tokens": 3},
    "llama-3.1-8b-instant": {"input_per_1k_tokens": 1, "output_per_1k_tokens": 1},
    "gemma2-9b-it": {"input_per_1k_tokens": 1, "output_per_1k_tokens": 1},
    "mixtral-8x7b-32768": {"input_per_1k_tokens": 1, "output_per_1k_tokens": 1},
    "llama-3.3-70b-specdec": {"input_per_1k_tokens": 2, "output_per_1k_tokens": 3},
}


async def process_chat(agent: dict, message: str,
                       conversation_history: list,
                       tenant_api_keys: dict = None) -> dict:
    """Full RAG pipeline: detect language -> embed query -> search -> generate."""
    keys = tenant_api_keys or {}

    # 1. Detect language
    detected_lang = detect_language(message)

    # 2. Embed query for retrieval (uses tenant's Gemini key)
    gemini_key = keys.get("gemini_key", "")
    if not gemini_key:
        raise ValueError("Gemini API key is required for embeddings. Please add your Gemini key in Settings.")
    gemini = GeminiClient(api_key=gemini_key)
    query_embeddings = await gemini.embed([message], task_type="RETRIEVAL_QUERY")
    query_embedding = query_embeddings[0]

    # 3. Vector search for relevant context
    agent_id = agent.get("_id", agent.get("id", ""))
    tenant_id = agent.get("tenant_id", "")

    results = await vector_search(
        query_embedding=query_embedding,
        agent_id=str(agent_id),
        tenant_id=str(tenant_id),
        top_k=5,
    )

    # 4. Build context from retrieved chunks
    context_parts = []
    for r in results:
        source = r.get("metadata", {}).get("source_label", "Unknown")
        context_parts.append(f"[Source: {source}]\n{r['text']}")
    context = "\n\n---\n\n".join(context_parts) if context_parts else "No specific business information available."

    # 5. Build system prompt
    system_prompt = build_system_prompt(agent, context, detected_lang)

    # 6. Prepare messages (include history, last 5 turns = 10 messages)
    messages = []
    for h in conversation_history[-10:]:
        messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": message})

    # 7. Call LLM
    ai_config = agent.get("ai_config", {})
    default_provider = getattr(settings, "DEFAULT_AI_PROVIDER", "gemini") if hasattr(settings, "DEFAULT_AI_PROVIDER") else "gemini"
    default_models = {"gemini": "gemini-2.0-flash", "openai": "gpt-4o-mini", "groq": "llama-3.3-70b-versatile"}
    provider = ai_config.get("model_provider") or default_provider
    model = ai_config.get("model_name") or default_models.get(provider, "gemini-2.0-flash")

    # Replace deprecated models with their successors
    DEPRECATED_MODELS = {
        "gemini-1.5-flash": "gemini-2.0-flash",
        "gemini-1.5-pro": "gemini-2.0-flash",
    }
    model = DEPRECATED_MODELS.get(model, model)

    temperature = ai_config.get("temperature", 0.7)
    max_tokens = ai_config.get("max_tokens", 500)

    if provider == "openai":
        api_key = keys.get("openai_key", "")
        if not api_key:
            raise ValueError("OpenAI API key is required. Please add your OpenAI key in Settings.")
        client = OpenAIClient(api_key=api_key)
        result = await client.chat(
            model=model, messages=messages,
            system_prompt=system_prompt,
            temperature=temperature, max_tokens=max_tokens,
        )
    elif provider == "groq":
        api_key = keys.get("groq_key", "")
        if not api_key:
            raise ValueError("Groq API key is required. Please add your Groq key in Settings.")
        client = GroqClient(api_key=api_key)
        result = await client.chat(
            model=model, messages=messages,
            system_prompt=system_prompt,
            temperature=temperature, max_tokens=max_tokens,
        )
    else:
        result = await gemini.chat(
            model=model, messages=messages,
            system_prompt=system_prompt,
            temperature=temperature, max_tokens=max_tokens,
        )

    # 8. Calculate credits
    input_tokens = result.get("input_tokens", 0)
    output_tokens = result.get("output_tokens", 0)
    total_tokens = input_tokens + output_tokens

    costs = CREDIT_COSTS.get(model, CREDIT_COSTS["gemini-2.0-flash"])
    import math
    credits_used = (
        math.ceil(input_tokens / 1000) * costs["input_per_1k_tokens"]
        + math.ceil(output_tokens / 1000) * costs["output_per_1k_tokens"]
    )

    return {
        "reply": result["text"],
        "detected_language": detected_lang,
        "model_used": model,
        "tokens_used": total_tokens,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "credits_used": credits_used,
        "context_chunks": len(results),
    }
