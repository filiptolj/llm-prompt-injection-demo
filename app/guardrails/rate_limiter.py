import time
from collections import defaultdict, deque
from ..config import settings

class RateLimiter:
    def __init__(self, limit_per_minute: int):
        self.limit = limit_per_minute
        self.hits = defaultdict(lambda: deque())

    def allow(self, key: str) -> bool:
        now = time.time()
        window_start = now - 60.0
        q = self.hits[key]
        while q and q[0] < window_start:
            q.popleft()
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True

rate_limiter = RateLimiter(settings.rate_limit_per_minute)
