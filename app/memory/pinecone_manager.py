from datetime import datetime
from typing import Dict, List, Optional

from pinecone import Pinecone

from app.core.config import get_settings


class PineconeMemoryManager:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.pinecone_api_key:
            raise EnvironmentError("PINECONE_API_KEY is not set.")
        if not settings.pinecone_index:
            raise EnvironmentError("PINECONE_INDEX is not set.")
        self._index_name = settings.pinecone_index
        self._host = settings.pinecone_host or None
        self._client = Pinecone(api_key=settings.pinecone_api_key)

    def _index(self):
        if self._host:
            return self._client.Index(name=self._index_name, host=self._host)
        return self._client.Index(self._index_name)

    def upsert_memory(
        self,
        memory_id: str,
        embedding: List[float],
        content: str,
        user_id: str,
        memory_type: str,
    ) -> None:
        metadata = {
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
            "memory_type": memory_type,
            "content": content,
        }
        self._index().upsert(
            vectors=[(memory_id, embedding, metadata)],
            namespace=user_id,
        )

    def query_memories(
        self, embedding: List[float], user_id: str, top_k: int
    ) -> List[Dict[str, str]]:
        results = self._index().query(
            vector=embedding,
            top_k=top_k,
            include_metadata=True,
            namespace=user_id,
            filter={"user_id": {"$eq": user_id}},
        )
        memories = []
        for match in results.get("matches", []):
            meta = match.get("metadata", {}) or {}
            content = meta.get("content", "")
            if content:
                memories.append(
                    {
                        "content": content,
                        "memory_type": meta.get("memory_type", "fact"),
                        "timestamp": meta.get("timestamp", ""),
                    }
                )
        return memories
