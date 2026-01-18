from typing import List, Dict

from openai import OpenAI

from app.core.config import get_settings
from app.llm.base import LLMClient


class OpenAIClient(LLMClient):
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.openai_api_key:
            raise EnvironmentError("OPENAI_API_KEY is not set.")
        self._chat_model = settings.openai_chat_model
        self._embed_model = settings.openai_embed_model
        self._client = OpenAI(api_key=settings.openai_api_key)

    def chat(self, messages: List[Dict[str, str]]) -> str:
        response = self._client.chat.completions.create(
            model=self._chat_model,
            temperature=0.2,
            messages=messages,
        )
        return (response.choices[0].message.content or "").strip()

    def embed(self, texts: List[str]) -> List[List[float]]:
        response = self._client.embeddings.create(
            model=self._embed_model,
            input=texts,
        )
        return [item.embedding for item in response.data]
