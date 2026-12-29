"""In-process sliding-window rate limiter for the endpoints that call the model.

Every new or retried analysis costs a model call, so these are the endpoints an
abusive client would hammer. Single-host deployment means a process-local
limiter is enough; put a shared store behind it if you ever run replicas.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, limit: int, window_seconds: float, clock=time.monotonic) -> None:
        self.limit = limit
        self.window = window_seconds
        self.clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> float | None:
        """Record a hit for `key`. Returns None if allowed, else seconds until the next slot."""
        if self.limit <= 0:
            return None  # disabled
        now = self.clock()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                return max(0.0, self.window - (now - hits[0]))
            hits.append(now)
            if len(self._hits) > 10_000:  # bound memory under many distinct clients
                for k in [k for k, v in self._hits.items() if not v]:
                    del self._hits[k]
            return None
