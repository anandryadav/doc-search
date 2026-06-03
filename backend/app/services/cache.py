import json
from typing import Any

from redis import Redis
from redis.exceptions import RedisError

from app.core.config import get_settings


class CacheService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = Redis.from_url(self.settings.redis_url, decode_responses=True)
        self.memory_cache: dict[str, Any] = {}
        self.tenant_versions: dict[str, int] = {}

    def ping(self) -> bool:
        try:
            return bool(self.client.ping())
        except RedisError:
            return False

    def tenant_version(self, tenant_id: str) -> int:
        key = f"tenant-version:{tenant_id}"
        try:
            value = self.client.get(key)
            return int(value or 0)
        except (RedisError, ValueError):
            return self.tenant_versions.get(tenant_id, 0)

    def invalidate_tenant(self, tenant_id: str) -> None:
        key = f"tenant-version:{tenant_id}"
        try:
            self.client.incr(key)
            return
        except RedisError:
            self.tenant_versions[tenant_id] = self.tenant_versions.get(tenant_id, 0) + 1

    def search_key(self, tenant_id: str, query: str, limit: int) -> str:
        version = self.tenant_version(tenant_id)
        normalized_query = " ".join(query.lower().split())
        return f"search:{tenant_id}:v{version}:{normalized_query}:{limit}"

    def get_json(self, key: str) -> Any | None:
        try:
            value = self.client.get(key)
            return json.loads(value) if value else None
        except RedisError:
            return self.memory_cache.get(key)

    def set_json(self, key: str, value: Any, ttl_seconds: int) -> None:
        try:
            self.client.setex(key, ttl_seconds, json.dumps(value, default=str))
            return
        except RedisError:
            self.memory_cache[key] = value


cache_service = CacheService()

