"""Utility functions for rate limiting, caching, and retries."""

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable, TypeVar

# Cache directory
CACHE_DIR = Path.home() / ".cache" / "book-summarizer"
CACHE_EXPIRY_HOURS = 24

T = TypeVar("T")


def exponential_backoff_retry(
    func: Callable[[], T],
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 10.0,
    retry_on: Callable[[Exception], bool] | None = None,
) -> T:
    """Execute a function with exponential backoff retry logic.

    Args:
        func: The function to execute.
        max_retries: Maximum number of retry attempts.
        base_delay: Initial delay in seconds (doubles each retry).
        max_delay: Maximum delay between retries.
        retry_on: Optional function to check if exception is retryable.
                  If None, retries on all exceptions.

    Returns:
        The result of the function call.

    Raises:
        The last exception if all retries fail.
    """
    last_exception: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            return func()
        except Exception as e:
            last_exception = e

            # Check if we should retry this exception
            if retry_on is not None and not retry_on(e):
                raise

            # Don't sleep after the last attempt
            if attempt < max_retries:
                delay = min(base_delay * (2 ** attempt), max_delay)
                time.sleep(delay)

    raise last_exception  # type: ignore


def is_rate_limit_error(error: Exception) -> bool:
    """Check if an exception indicates rate limiting.

    Args:
        error: The exception to check.

    Returns:
        True if the error indicates rate limiting.
    """
    error_str = str(error).lower()
    return (
        "429" in error_str
        or "rate limit" in error_str
        or "quota" in error_str
        or "too many requests" in error_str
    )


def get_cache_path(key: str) -> Path:
    """Get the cache file path for a given key.

    Args:
        key: The cache key (will be hashed).

    Returns:
        Path to the cache file.
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key_hash = hashlib.md5(key.encode()).hexdigest()
    return CACHE_DIR / f"{key_hash}.json"


def get_cached(key: str) -> dict | None:
    """Get a cached value if it exists and is not expired.

    Args:
        key: The cache key.

    Returns:
        The cached data dict, or None if not found/expired.
    """
    cache_path = get_cache_path(key)

    if not cache_path.exists():
        return None

    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        cached_time = data.get("_cached_at", 0)
        expiry_seconds = CACHE_EXPIRY_HOURS * 3600

        if time.time() - cached_time > expiry_seconds:
            # Cache expired, delete it
            cache_path.unlink(missing_ok=True)
            return None

        return data.get("value")
    except (json.JSONDecodeError, KeyError):
        return None


def set_cached(key: str, value: dict) -> None:
    """Store a value in the cache.

    Args:
        key: The cache key.
        value: The data to cache (must be JSON-serializable).
    """
    cache_path = get_cache_path(key)

    data = {
        "_cached_at": time.time(),
        "value": value,
    }

    cache_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def clear_cache() -> int:
    """Clear all cached data.

    Returns:
        Number of cache files deleted.
    """
    if not CACHE_DIR.exists():
        return 0

    count = 0
    for cache_file in CACHE_DIR.glob("*.json"):
        cache_file.unlink()
        count += 1

    return count
