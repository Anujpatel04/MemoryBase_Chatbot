from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import redis.asyncio as redis

from app.core.config import settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.client = redis.from_url(settings.redis_url, decode_responses=True)

    async def dispatch(self, request: Request, call_next):
        ip = request.client.host if request.client else "unknown"
        key = f"rate:{ip}"
        count = await self.client.incr(key)
        if count == 1:
            await self.client.expire(key, self.window_seconds)
        if count > self.max_requests:
            return JSONResponse(
                status_code=429,
                content={"error": "Rate limit exceeded"},
            )
        return await call_next(request)
