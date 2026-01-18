from typing import AsyncGenerator, Dict, List

from openai import AsyncOpenAI

from app.core.config import settings


class LLMClient:
    def __init__(self) -> None:
        if not settings.openai_api_key:
            raise EnvironmentError("OPENAI_API_KEY is not set.")
        self._chat_model = settings.openai_chat_model
        self._embed_model = settings.openai_embed_model
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def chat(self, messages: List[Dict[str, str]]) -> str:
        response = await self._client.chat.completions.create(
            model=self._chat_model,
            temperature=0.2,
            messages=messages,
        )
        return (response.choices[0].message.content or "").strip()

    async def stream_chat(self, messages: List[Dict[str, str]]) -> AsyncGenerator[str, None]:
        stream = await self._client.chat.completions.create(
            model=self._chat_model,
            temperature=0.2,
            messages=messages,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content

    async def embed(self, texts: List[str]) -> List[List[float]]:
        response = await self._client.embeddings.create(
            model=self._embed_model,
            input=texts,
        )
        return [item.embedding for item in response.data]
