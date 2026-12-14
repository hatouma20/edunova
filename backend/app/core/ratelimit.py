import threading
import time
from collections import deque

from app.core.errors import ApiError


class RateLimiter:
    """Fenêtre glissante en mémoire : suffisant tant qu'il n'y a qu'un processus API."""

    def __init__(self, max_hits: int, window_seconds: int) -> None:
        self.max_hits = max_hits
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        with self._lock:
            hits = self._hits.get(key)
            if not hits:
                return
            limit = time.monotonic() - self.window
            while hits and hits[0] < limit:
                hits.popleft()
            if len(hits) >= self.max_hits:
                raise ApiError(429, "too_many_attempts", "Too many attempts, try again later")

    def hit(self, key: str) -> None:
        with self._lock:
            if len(self._hits) > 10_000:
                limit = time.monotonic() - self.window
                self._hits = {k: v for k, v in self._hits.items() if v and v[-1] >= limit}
            self._hits.setdefault(key, deque()).append(time.monotonic())

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)
