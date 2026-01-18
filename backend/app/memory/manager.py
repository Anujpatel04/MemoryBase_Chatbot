import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, List

from pinecone import Pinecone

from app.core.config import settings


class MemoryManager:
    def __init__(self) -> None:
        if not settings.pinecone_api_key:
            raise EnvironmentError("PINECONE_API_KEY is not set.")
        if not settings.pinecone_index:
            raise EnvironmentError("PINECONE_INDEX is not set.")
        self._client = Pinecone(api_key=settings.pinecone_api_key)
        self._index = self._client.Index(
            name=settings.pinecone_index,
            host=settings.pinecone_host or None,
        )
        self._dimension = self._get_index_dimension()

    def _get_index_dimension(self) -> int:
        try:
            stats = self._index.describe_index_stats()
            if isinstance(stats, dict):
                dimension = stats.get("dimension")
                if isinstance(dimension, int) and dimension > 0:
                    return dimension
            dimension = getattr(stats, "dimension", None)
            if isinstance(dimension, int) and dimension > 0:
                return dimension
        except Exception:
            logging.getLogger("memory").exception("memory_index_dimension_failed")
        return settings.pinecone_vector_dim

    def _normalize_embedding(self, embedding: List[float]) -> List[float]:
        if self._dimension <= 0:
            return embedding
        if len(embedding) == self._dimension:
            return embedding
        logger = logging.getLogger("memory")
        if len(embedding) > self._dimension:
            logger.warning(
                "memory_embedding_truncated",
                extra={"expected": self._dimension, "actual": len(embedding)},
            )
            return embedding[: self._dimension]
        logger.warning(
            "memory_embedding_padded",
            extra={"expected": self._dimension, "actual": len(embedding)},
        )
        return embedding + [0.0] * (self._dimension - len(embedding))

    def retrieve_memories(self, embedding: List[float], user_id: str, top_k: int) -> List[Dict[str, str]]:
        logger = logging.getLogger("memory")
        embedding = self._normalize_embedding(embedding)
        results = self._index.query(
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
        logger.info(
            "memory_retrieval",
            extra={"user_id": user_id, "returned": len(memories), "top_k": top_k},
        )
        return memories

    def store_memory(self, memory_id: str, embedding: List[float], content: str, user_id: str, memory_type: str) -> None:
        metadata = {
            "user_id": user_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "memory_type": memory_type,
            "content": content,
        }
        embedding = self._normalize_embedding(embedding)
        self._index.upsert(vectors=[(memory_id, embedding, metadata)], namespace=user_id)

    def expire_old_memories(self, user_id: str) -> int:
        cutoff = datetime.now(timezone.utc) - timedelta(days=settings.memory_ttl_days)
        results = self._index.query(
            vector=[0.0] * self._dimension,
            top_k=100,
            include_metadata=True,
            namespace=user_id,
            filter={"user_id": {"$eq": user_id}},
        )
        to_delete = []
        for match in results.get("matches", []):
            meta = match.get("metadata", {}) or {}
            ts = meta.get("timestamp", "")
            try:
                ts_dt = datetime.fromisoformat(ts)
                if ts_dt < cutoff:
                    to_delete.append(match.get("id"))
            except Exception:
                continue
        if to_delete:
            self._index.delete(ids=to_delete, namespace=user_id)
        return len(to_delete)
