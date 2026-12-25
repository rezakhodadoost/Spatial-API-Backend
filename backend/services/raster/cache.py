"""Small thread-safe process-local cache for immutable raster statistics."""
from copy import deepcopy
from functools import wraps
from threading import RLock
from time import monotonic
import os


def raster_statistics_cache(path_provider, ttl_seconds=None):
    """Cache only successful results, invalidate on file identity/mtime/size change."""
    ttl = float(os.getenv("RASTER_CACHE_TTL_SECONDS", "60")) if ttl_seconds is None else ttl_seconds
    if not 0 <= ttl <= 86400:
        raise ValueError("RASTER_CACHE_TTL_SECONDS must be between 0 and 86400")

    def decorate(function):
        lock = RLock()
        cached = None

        @wraps(function)
        def wrapper():
            nonlocal cached
            path = path_provider()
            stat = path.stat()
            key = (str(path), stat.st_ino, stat.st_mtime_ns, stat.st_size)
            with lock:
                if ttl and cached and cached[0] == key and cached[1] > monotonic():
                    return deepcopy(cached[2])
                result = function()
                if ttl:
                    cached = (key, monotonic() + ttl, deepcopy(result))
                return result

        return wrapper
    return decorate
