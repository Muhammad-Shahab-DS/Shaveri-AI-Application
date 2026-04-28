from openai import AsyncOpenAI


class GroqClient:
    def __init__(self, api_key: str):
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )

    async def chat(self, model: str, messages: list, system_prompt: str,
                   temperature: float = 0.7, max_tokens: int = 500) -> dict:
        formatted = [{"role": "system", "content": system_prompt}]
        for m in messages:
            formatted.append({"role": m["role"], "content": m["content"]})

        response = await self.client.chat.completions.create(
            model=model,
            messages=formatted,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        choice = response.choices[0]
        usage = response.usage

        return {
            "text": choice.message.content,
            "input_tokens": usage.prompt_tokens,
            "output_tokens": usage.completion_tokens,
        }
