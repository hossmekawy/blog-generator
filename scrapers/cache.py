"""
Simple in-process trend cache with TTL.
Keyed by (scraper_name, category).
"""
import time
from threading import Lock

_cache: dict = {}
_lock = Lock()


def get(scraper: str, category: str):
    key = (scraper, category.lower())
    with _lock:
        entry = _cache.get(key)
        if entry and (time.time() - entry["ts"]) < entry["ttl"]:
            return entry["data"]
    return None


def set(scraper: str, category: str, data: list, ttl: int = 1800):
    key = (scraper, category.lower())
    with _lock:
        _cache[key] = {"data": data, "ts": time.time(), "ttl": ttl}


def invalidate(scraper: str = None, category: str = None):
    with _lock:
        if scraper is None and category is None:
            _cache.clear()
        else:
            to_delete = [
                k for k in _cache
                if (scraper is None or k[0] == scraper)
                and (category is None or k[1] == category.lower())
            ]
            for k in to_delete:
                del _cache[k]
