"""Phase 8: Simple sliding-window login rate limiter."""

import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException, status


class SlidingWindowRateLimiter:
    def __init__(self, max_attempts: int = 20, window_seconds: int = 60) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: Dict[str, Deque[float]] = defaultdict(deque)

    def check_and_record(self, key: str) -> None:
        now = time.time()
        bucket = self._attempts[key]
        while bucket and now - bucket[0] > self.window_seconds:
            bucket.popleft()
        if len(bucket) >= self.max_attempts:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many login attempts. Please wait a minute and try again.",
            )
        bucket.append(now)

    def reset(self, key: str) -> None:
        self._attempts.pop(key, None)


login_rate_limiter = SlidingWindowRateLimiter(max_attempts=20, window_seconds=60)
