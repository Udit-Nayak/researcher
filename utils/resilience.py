"""
Utility functions for resilience, error handling, and caching.
Provides exponential backoff retry, error logging, and query caching.
"""

import logging
import time
from functools import wraps
from typing import Any, Callable, Dict, Optional, Tuple

logger = logging.getLogger(__name__)


class ExponentialBackoffRetry:
    """
    Exponential backoff retry decorator for API calls.
    
    Retries with exponential backoff on failure:
    - 1st retry: 2 seconds
    - 2nd retry: 4 seconds  
    - 3rd retry: 8 seconds
    """
    
    def __init__(self, max_retries: int = 3, base_delay: float = 2.0):
        """
        Initialize retry decorator.
        
        Args:
            max_retries: Maximum number of retries (default: 3)
            base_delay: Base delay in seconds (default: 2.0)
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
    
    def __call__(self, func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(self.max_retries + 1):
                try:
                    result = func(*args, **kwargs)
                    if attempt > 0:
                        logger.info(f"✓ {func.__name__} succeeded on attempt {attempt + 1}")
                    return result
                
                except Exception as e:
                    last_exception = e
                    error_msg = str(e)
                    
                    # Don't retry on validation errors
                    if "validation" in error_msg.lower() or "value_error" in error_msg.lower():
                        logger.error(f"✗ {func.__name__} validation failed: {error_msg}")
                        raise
                    
                    # Check if it's a rate limit error
                    is_rate_limit = any(x in error_msg.lower() for x in ["429", "rate_limit", "quota"])
                    
                    if attempt < self.max_retries:
                        delay = self.base_delay ** (attempt + 1)
                        error_type = "rate limit" if is_rate_limit else "error"
                        logger.warning(
                            f"✗ {func.__name__} {error_type} (attempt {attempt + 1}/{self.max_retries + 1}). "
                            f"Retrying in {delay}s... ({error_msg[:80]})"
                        )
                        time.sleep(delay)
                    else:
                        logger.error(
                            f"✗ {func.__name__} failed after {self.max_retries + 1} attempts: {error_msg}"
                        )
            
            raise last_exception
        
        return wrapper


def with_retry(max_retries: int = 3, base_delay: float = 2.0) -> Callable:
    """
    Decorator to add exponential backoff retry to any function.
    
    Usage:
        @with_retry(max_retries=3, base_delay=2.0)
        def my_function():
            # Function that might fail
            pass
    
    Args:
        max_retries: Maximum number of retries
        base_delay: Base delay for exponential backoff
    
    Returns:
        Decorated function with retry logic
    """
    return ExponentialBackoffRetry(max_retries=max_retries, base_delay=base_delay)


class SimpleCache:
    """
    Simple in-memory cache for query results.
    Useful for caching search API results within a session.
    """
    
    def __init__(self, max_size: int = 100):
        """
        Initialize cache.
        
        Args:
            max_size: Maximum number of entries to cache
        """
        self.cache: Dict[str, Tuple[Any, float]] = {}
        self.max_size = max_size
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            key: Cache key
        
        Returns:
            Cached value or None if not found
        """
        if key in self.cache:
            value, timestamp = self.cache[key]
            logger.debug(f"Cache hit for key: {key}")
            return value
        return None
    
    def set(self, key: str, value: Any) -> None:
        """
        Set value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
        """
        if len(self.cache) >= self.max_size:
            # Remove oldest entry
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
            del self.cache[oldest_key]
            logger.debug(f"Cache evicted oldest entry: {oldest_key}")
        
        self.cache[key] = (value, time.time())
        logger.debug(f"Cached value for key: {key}")
    
    def clear(self) -> None:
        """Clear all cache entries."""
        self.cache.clear()
        logger.debug("Cache cleared")
    
    def size(self) -> int:
        """Get current cache size."""
        return len(self.cache)


def log_error(state, stage: str, error_message: str) -> None:
    """
    Log an error to pipeline state without crashing.
    
    Args:
        state: PipelineState object
        stage: Pipeline stage where error occurred
        error_message: Error message to log
    """
    full_message = f"[{stage}] {error_message}"
    state.errors.append(full_message)
    logger.warning(f"Pipeline error: {full_message}")


def handle_agent_error(state, stage: str, error: Exception, fallback_value: Any = None) -> Any:
    """
    Handle agent errors gracefully.
    
    Args:
        state: PipelineState object
        stage: Pipeline stage name
        error: The exception that occurred
        fallback_value: Value to return if error occurs
    
    Returns:
        Fallback value to continue pipeline
    """
    error_msg = f"{type(error).__name__}: {str(error)[:100]}"
    log_error(state, stage, error_msg)
    return fallback_value if fallback_value is not None else state


# Global cache instance for search queries
query_cache = SimpleCache(max_size=100)


if __name__ == "__main__":
    # Test retry decorator
    attempt_count = 0
    
    @with_retry(max_retries=2, base_delay=0.5)
    def test_function():
        global attempt_count
        attempt_count += 1
        if attempt_count < 2:
            raise ValueError("Temporary error")
        return "Success!"
    
    result = test_function()
    print(f"Result: {result}")
    print(f"Attempts: {attempt_count}")
    
    # Test cache
    cache = SimpleCache(max_size=5)
    cache.set("key1", "value1")
    print(f"Cache get: {cache.get('key1')}")
    print(f"Cache miss: {cache.get('key2')}")
    print(f"Cache size: {cache.size()}")
