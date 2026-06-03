import time
from dataclasses import dataclass

from fastapi import HTTPException, status
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.services.cache import cache_service


@dataclass
class WindowCounter:
    count: int
    expires_at: float


class RateLimiter:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.memory: dict[str, WindowCounter] = {}

    def check(self, tenant_id: str) -> None:
        limit = self.settings.rate_limit_requests
        window = self.settings.rate_limit_window_seconds
        key = f"rate:{tenant_id}:{int(time.time() // window)}"
        try:
            count = cache_service.client.incr(key)
            if count == 1:
                cache_service.client.expire(key, window)
        except RedisError:
            now = time.time()
            counter = self.memory.get(key)
            if counter is None or counter.expires_at <= now:
                counter = WindowCounter(count=0, expires_at=now + window)
            counter.count += 1
            self.memory[key] = counter
            count = counter.count

        if count > limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Tenant rate limit exceeded",
            )


rate_limiter = RateLimiter()

