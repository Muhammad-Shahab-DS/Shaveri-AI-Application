import google.generativeai as genai


class GeminiClient:
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)

    async def chat(self, model: str, messages: list, system_prompt: str,
                   temperature: float = 0.7, max_tokens: int = 500) -> dict:
        model_obj = genai.GenerativeModel(
            model_name=model,
            system_instruction=system_prompt,
            generation_config=genai.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
            ),
        )

        # Format messages for Gemini
        history = []
        for m in messages[:-1]:
            role = "user" if m["role"] == "user" else "model"
            history.append({"role": role, "parts": [m["content"]]})

        chat_session = model_obj.start_chat(history=history)
        last_message = messages[-1]["content"] if messages else ""

        response = await chat_session.send_message_async(last_message)

        input_tokens = getattr(response.usage_metadata, "prompt_token_count", 0)
        output_tokens = getattr(response.usage_metadata, "candidates_token_count", 0)

        return {
            "text": response.text,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
        }

    async def embed(self, texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list:
        result = genai.embed_content(
            model="models/gemini-embedding-001",
            content=texts,
            task_type=task_type,
        )
        embeddings = result["embedding"]
        # If single text, wrap in list
        if texts and not isinstance(embeddings[0], list):
            embeddings = [embeddings]
        return embeddings
