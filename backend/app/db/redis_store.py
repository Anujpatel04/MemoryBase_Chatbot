import json
from datetime import datetime
from typing import Dict, List, Optional

import redis.asyncio as redis

from app.core.config import settings


class RedisStore:
    def __init__(self) -> None:
        self._client = redis.from_url(settings.redis_url, decode_responses=True)

    async def add_message(self, user_id: str, conversation_id: str, role: str, content: str) -> None:
        key = f"conv:{user_id}:{conversation_id}:messages"
        payload = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
        }
        await self._client.rpush(key, json.dumps(payload))

    async def get_recent_messages(self, user_id: str, conversation_id: str, limit: int) -> List[Dict[str, str]]:
        key = f"conv:{user_id}:{conversation_id}:messages"
        items = await self._client.lrange(key, -limit, -1)
        return [json.loads(item) for item in items]

    async def list_conversations(self, user_id: str) -> List[Dict[str, str]]:
        key = f"user:{user_id}:conversations"
        items = await self._client.lrange(key, 0, -1)
        return [json.loads(item) for item in items]

    async def get_conversation(self, user_id: str, conversation_id: str) -> Optional[Dict[str, str]]:
        key = f"user:{user_id}:conversation:{conversation_id}"
        data = await self._client.get(key)
        return json.loads(data) if data else None

    async def create_conversation(self, user_id: str, conversation_id: str, title: str) -> Dict[str, str]:
        payload = {
            "id": conversation_id,
            "title": title,
            "created_at": datetime.utcnow().isoformat(),
        }
        await self._client.set(f"user:{user_id}:conversation:{conversation_id}", json.dumps(payload))
        await self._client.lpush(f"user:{user_id}:conversations", json.dumps(payload))
        return payload

    async def store_refresh_token(self, user_id: str, refresh_token: str) -> None:
        await self._client.set(f"user:{user_id}:refresh", refresh_token)

    async def get_refresh_token(self, user_id: str) -> Optional[str]:
        return await self._client.get(f"user:{user_id}:refresh")

    async def get_user(self, email: str) -> Optional[Dict[str, str]]:
        key = f"user:{email}:profile"
        data = await self._client.get(key)
        return json.loads(data) if data else None

    async def create_user(self, email: str, password_hash: str, role: str = "user") -> Dict[str, str]:
        payload = {"email": email, "password_hash": password_hash, "role": role}
        await self._client.set(f"user:{email}:profile", json.dumps(payload))
        return payload
