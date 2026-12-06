"""Process-local Redis-compatible store for a single development server only."""

from __future__ import annotations

from threading import RLock
from time import time


class DevelopmentAuthStore:
    """Keep development rate limits and token revocations working without Redis.

    This store is intentionally process-local and is only installed by the
    development lifespan when REDIS_URL is absent. It must not be used in a
    multi-worker or production deployment.
    """

    def __init__(self) -> None:
        self._lock = RLock()
        self._values: dict[str, tuple[str, float | None]] = {}

    def eval(self, script: str, numkeys: int, *args: object) -> list[int] | tuple[int, int]:
        del script
        now = time()
        with self._lock:
            if numkeys == 1:
                key, window_ms = str(args[0]), int(args[1])
                count, expires_at = self._counter(key, now)
                if expires_at is None:
                    expires_at = now + window_ms / 1000
                count += 1
                self._values[key] = (str(count), expires_at)
                return count, max(0, int((expires_at - now) * 1000))

            if numkeys < 1 or len(args) != numkeys * 3:
                raise ValueError("Invalid rate-limit arguments")
            keys = [str(value) for value in args[:numkeys]]
            limits = [int(value) for value in args[numkeys : 2 * numkeys]]
            windows = [int(value) for value in args[2 * numkeys :]]
            rows: list[tuple[int, int]] = []
            for key, window_ms in zip(keys, windows):
                count, expires_at = self._counter(key, now)
                if expires_at is None:
                    expires_at = now + window_ms / 1000
                count += 1
                self._values[key] = (str(count), expires_at)
                rows.append((count, max(0, int((expires_at - now) * 1000))))
            allowed = all(count <= limit for (count, _), limit in zip(rows, limits))
            remaining = min(max(limit - count, 0) for (count, _), limit in zip(rows, limits))
            retry_after = max(
                (max(1, (ttl + 999) // 1000) for (count, ttl), limit in zip(rows, limits) if count > limit),
                default=0,
            )
            response = [int(allowed), remaining, retry_after]
            for count, ttl in rows:
                response.extend((count, ttl))
            return response

    def _counter(self, key: str, now: float) -> tuple[int, float | None]:
        value = self._values.get(key)
        if value is None or (value[1] is not None and value[1] <= now):
            return 0, None
        return int(value[0]), value[1]

    def exists(self, name: str) -> int:
        with self._lock:
            value = self._values.get(name)
            if value is None:
                return 0
            if value[1] is not None and value[1] <= time():
                self._values.pop(name, None)
                return 0
            return 1

    def set(self, name: str, value: str, *, pxat: int) -> bool:
        expires_at = pxat / 1000
        if expires_at <= time():
            return False
        with self._lock:
            self._values[name] = (value, expires_at)
        return True
