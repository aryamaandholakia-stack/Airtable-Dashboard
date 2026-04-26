"""Redis-backed cache with a graceful in-memory fallback for local dev."""

from __future__ import annotations

import json
import time
from typing import Any

try:
    import redis  # type: ignore
except ImportError:  # pragma: no cover
    redis = None  # type: ignore


class _MemoryCache:
    def __init__(self) -> None:
        self._d: dict[str, tuple[float, str]] = {}

    def get(self, key: str) -> str | None:
        v = self._d.get(key)
        if v is None:
            return None
        expires_at, payload = v
        if time.time() >= expires_at:
            self._d.pop(key, None)
            return None
        return payload

    def setex(self, key: str, ttl: int, value: str) -> None:
        self._d[key] = (time.time() + ttl, value)

    def delete(self, key: str) -> None:
        self._d.pop(key, None)

    def lpush(self, key: str, value: str) -> None:
        existing = json.loads(self._d.get(key, (0, "[]"))[1]) if key in self._d else []
        existing.insert(0, value)
        self._d[key] = (time.time() + 365 * 24 * 3600, json.dumps(existing))

    def lrange(self, key: str, start: int, end: int) -> list[str]:
        existing = json.loads(self._d.get(key, (0, "[]"))[1]) if key in self._d else []
        if end == -1:
            return existing[start:]
        return existing[start : end + 1]


class Cache:
    """Tiny common interface so the rest of the code doesn't care which is in use."""

    def __init__(self, redis_url: str = ""):
        self._impl: Any
        self.kind: str
        if redis_url and redis is not None:
            self._impl = redis.Redis.from_url(redis_url, decode_responses=True)
            self.kind = "redis"
        else:
            self._impl = _MemoryCache()
            self.kind = "memory"

    def get_json(self, key: str) -> Any | None:
        raw = self._impl.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (TypeError, ValueError):
            return None

    def set_json(self, key: str, value: Any, ttl: int) -> None:
        self._impl.setex(key, ttl, json.dumps(value, default=str))

    def delete(self, key: str) -> None:
        self._impl.delete(key)

    def push_history(self, key: str, value: dict) -> None:
        self._impl.lpush(key, json.dumps(value, default=str))

    def list_history(self, key: str, limit: int = 100) -> list[dict]:
        items = self._impl.lrange(key, 0, limit - 1)
        out: list[dict] = []
        for raw in items:
            try:
                out.append(json.loads(raw))
            except (TypeError, ValueError):
                continue
        return out
