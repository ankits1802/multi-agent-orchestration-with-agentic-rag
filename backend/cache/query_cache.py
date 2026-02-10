"""
Query Cache Module
==================
LRU cache with TTL support for caching LLM query results.
Tracks hit/miss statistics and estimated cost savings.
"""

import time
import threading
from collections import OrderedDict
from typing import Any, Optional
from dataclasses import dataclass, field

from config import settings


@dataclass
class CacheEntry:
    """Single cache entry with metadata."""
    value: Any
    created_at: float
    ttl: int
    access_count: int = 0
    estimated_cost: float = 0.0

    @property
    def is_expired(self) -> bool:
        return (time.time() - self.created_at) > self.ttl


@dataclass
class CacheStats:
    """Aggregate cache statistics."""
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    total_cost_saved: float = 0.0
    total_entries: int = 0

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0

    def to_dict(self) -> dict:
        return {
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "hit_rate": round(self.hit_rate * 100, 2),
            "total_cost_saved": round(self.total_cost_saved, 6),
            "total_entries": self.total_entries,
        }


class QueryCache:
    """
    Thread-safe LRU cache with TTL for query results.

    Features:
    - LRU eviction when max_size is reached
    - TTL-based expiration per entry
    - Hit/miss statistics tracking
    - Cost savings estimation
    """

    def __init__(
        self,
        max_size: int = None,
        default_ttl: int = None,
    ):
        self.max_size = max_size or settings.cache_max_size
        self.default_ttl = default_ttl or settings.cache_ttl_seconds
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.Lock()
        self._stats = CacheStats()

    def get(self, key: str) -> Optional[Any]:
        """
        Retrieve a cached value by key.
        Returns None on miss or expiration.
        """
        with self._lock:
            if key not in self._cache:
                self._stats.misses += 1
                return None

            entry = self._cache[key]
            if entry.is_expired:
                del self._cache[key]
                self._stats.misses += 1
                self._stats.total_entries = len(self._cache)
                return None

            # Move to end (most recently used)
            self._cache.move_to_end(key)
            entry.access_count += 1
            self._stats.hits += 1
            self._stats.total_cost_saved += entry.estimated_cost
            return entry.value

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        estimated_cost: float = 0.0,
    ) -> None:
        """
        Store a value in the cache.
        Evicts the least recently used entry if at capacity.
        """
        with self._lock:
            # If key exists, update it
            if key in self._cache:
                self._cache.move_to_end(key)
                self._cache[key] = CacheEntry(
                    value=value,
                    created_at=time.time(),
                    ttl=ttl or self.default_ttl,
                    estimated_cost=estimated_cost,
                )
            else:
                # Evict LRU if at capacity
                while len(self._cache) >= self.max_size:
                    self._cache.popitem(last=False)
                    self._stats.evictions += 1

                self._cache[key] = CacheEntry(
                    value=value,
                    created_at=time.time(),
                    ttl=ttl or self.default_ttl,
                    estimated_cost=estimated_cost,
                )

            self._stats.total_entries = len(self._cache)

    def invalidate(self, key: str) -> bool:
        """Remove a specific key from the cache."""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                self._stats.total_entries = len(self._cache)
                return True
            return False

    def clear(self) -> None:
        """Clear all cache entries."""
        with self._lock:
            self._cache.clear()
            self._stats.total_entries = 0

    def cleanup_expired(self) -> int:
        """Remove all expired entries. Returns count of removed entries."""
        with self._lock:
            expired_keys = [
                k for k, v in self._cache.items() if v.is_expired
            ]
            for k in expired_keys:
                del self._cache[k]
            self._stats.total_entries = len(self._cache)
            return len(expired_keys)

    @property
    def stats(self) -> dict:
        """Return cache statistics."""
        return self._stats.to_dict()

    def __len__(self) -> int:
        return len(self._cache)


# ---------------------------------------------------------------------------
# Global cache singleton
# ---------------------------------------------------------------------------
query_cache = QueryCache()
