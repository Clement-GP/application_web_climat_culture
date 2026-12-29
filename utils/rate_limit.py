"""Limitation légère des tentatives de connexion par adresse IP."""

from collections import defaultdict
from threading import Lock
from time import monotonic


class LoginRateLimiter:
    def __init__(self, max_attempts: int, window_seconds: int):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts = defaultdict(list)
        self._lock = Lock()

    def allowed(self, key: str) -> bool:
        now = monotonic()
        with self._lock:
            attempts = [t for t in self._attempts[key] if now - t < self.window_seconds]
            self._attempts[key] = attempts
            return len(attempts) < self.max_attempts

    def record_failure(self, key: str) -> None:
        with self._lock:
            self._attempts[key].append(monotonic())

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)
