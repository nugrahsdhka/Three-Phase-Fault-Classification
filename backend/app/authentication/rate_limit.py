"""Pembatas percobaan dengan jendela geser, disimpan di memori proses.

Cukup untuk satu proses API. Bila API dijalankan lebih dari satu proses, pindahkan ke
penyimpanan bersama.
"""

import math
import threading
import time
from collections import deque

from app.core.errors import AppError

_MAX_KEYS = 10_000


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window_seconds: int) -> None:
        """Catat satu percobaan; lempar 429 bila kuota jendela sudah habis."""
        now = time.monotonic()
        with self._lock:
            if len(self._hits) >= _MAX_KEYS and key not in self._hits:
                self._hits.pop(next(iter(self._hits)))
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] >= window_seconds:
                hits.popleft()
            if len(hits) >= limit:
                retry = math.ceil(window_seconds - (now - hits[0]))
                raise AppError(
                    429,
                    "too_many_requests",
                    "Terlalu banyak percobaan. Coba lagi nanti.",
                    headers={"Retry-After": str(retry)},
                )
            hits.append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)
