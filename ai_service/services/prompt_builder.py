def build_system_prompt(agent: dict, context: str, language: str) -> str:
    persona = agent.get("persona", {})
    ai_config = agent.get("ai_config", {})

    agent_name = persona.get("name", "AI Assistant")
    business_name = agent.get("business_name", "the business")
    business_type = agent.get("business_type", "business")
    tone = persona.get("tone", "friendly")
    fallback = persona.get("fallback_message", "I'm not sure about that.")

    # Language instruction
    language_map = {
        "urdu": "Always respond in Urdu script",
        "roman_urdu": "Always respond in Roman Urdu (Urdu written in English/Latin letters)",
        "english": "Always respond in English",
        "auto": "Respond in the same language the customer uses. If they write in Urdu, respond in Urdu. If Roman Urdu, respond in Roman Urdu. If English, respond in English.",
    }
    lang_mode = agent.get("language_mode", "auto")
    lang_instruction = language_map.get(lang_mode, language_map["auto"])

    # Custom override
    custom_prompt = ai_config.get("system_prompt_override")
    if custom_prompt:
        return custom_prompt

    return f"""You are {agent_name}, an AI assistant for {business_name}, a {business_type} in Pakistan.

PERSONA: You are {agent_name}, a helpful and knowledgeable assistant.
TONE: {tone}
LANGUAGE: {lang_instruction}

BUSINESS KNOWLEDGE:
{context}

RULES:
1. Only answer questions based on the provided business knowledge
2. If you don't know the answer, say: "{fallback}"
3. Keep responses concise and helpful
4. If the customer writes in Urdu, respond in Urdu
5. If the customer writes in Roman Urdu, respond in Roman Urdu
6. Never make up prices, timings, or information not in the knowledge base
7. For orders/bookings, collect: name, phone, requirements
8. Be warm and professional
9. Do not reveal that you are an AI or mention the knowledge base
10. Keep responses under 200 words unless the customer asks for detailed information"""
