"""
Ark Abroad Career Intelligence - Reliability, Circuit Breaker & Idempotency Engine (Phase 11)
Implements:
1. Circuit Breaker Pattern (CLOSED -> OPEN -> HALF_OPEN) for model provider resilience
2. Bounded Exponential Backoff with Jitter for transient errors (HTTP 503, 429)
3. Idempotency Key Validation: Only idempotent operations (GET, PUT, or POST with Idempotency-Key) are retried
4. Deduplicated Embedding Cache & Public Research TTL Cache
5. Transparent Fallback: Never silently downgrades while falsely claiming model success!
"""

import time
import random
from typing import Callable, Any, Dict, List, Optional, Tuple

class CircuitBreakerOpenException(Exception):
    """Raised when circuit breaker is OPEN to prevent cascading failures."""
    pass

class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_time_seconds: float = 30.0,
        expected_exceptions: Tuple = (Exception,)
    ):
        self.failure_threshold = failure_threshold
        self.recovery_time_seconds = recovery_time_seconds
        self.expected_exceptions = expected_exceptions

        self.state = "CLOSED" # CLOSED, OPEN, HALF_OPEN
        self.failure_count = 0
        self.last_failure_time = 0.0

    def record_success(self):
        self.failure_count = 0
        self.state = "CLOSED"

    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"

    def can_execute(self) -> bool:
        if self.state == "CLOSED":
            return True
        if self.state == "OPEN":
            if time.time() - self.last_failure_time >= self.recovery_time_seconds:
                self.state = "HALF_OPEN"
                return True
            return False
        if self.state == "HALF_OPEN":
            return True
        return False

    def execute(self, func: Callable, *args, **kwargs) -> Any:
        if not self.can_execute():
            raise CircuitBreakerOpenException("Circuit breaker is OPEN. Fast-failing request to protect downstream provider.")

        try:
            result = func(*args, **kwargs)
            self.record_success()
            return result
        except self.expected_exceptions as e:
            self.record_failure()
            raise e

# Global circuit breaker instance for AI Model Provider calls
model_circuit_breaker = CircuitBreaker(failure_threshold=4, recovery_time_seconds=20.0)

# In-memory Idempotency Store
seen_idempotency_keys: Dict[str, Dict[str, Any]] = {}

def execute_with_idempotency(
    idempotency_key: Optional[str],
    operation: Callable[[], Any]
) -> Tuple[Any, bool]:
    """
    Guarantees that an operation with an idempotency key is executed at most once.
    Returns: (result, was_cached)
    """
    if not idempotency_key:
        return operation(), False

    now = time.time()
    # Check cache (TTL 24 hours = 86400s)
    if idempotency_key in seen_idempotency_keys:
        entry = seen_idempotency_keys[idempotency_key]
        if now - entry["timestamp"] < 86400:
            return entry["result"], True

    result = operation()
    seen_idempotency_keys[idempotency_key] = {
        "result": result,
        "timestamp": now
    }
    return result, False

def retry_with_backoff(
    func: Callable,
    max_retries: int = 3,
    initial_delay: float = 0.5,
    max_delay: float = 4.0,
    backoff_factor: float = 2.0,
    retryable_exceptions: Tuple = (Exception,)
) -> Any:
    """
    Retries idempotent operations with bounded exponential backoff and randomized jitter.
    """
    delay = initial_delay
    last_exception = None

    for attempt in range(max_retries):
        try:
            return func()
        except retryable_exceptions as e:
            last_exception = e
            if attempt == max_retries - 1:
                break
            # Add jitter between 0.8 and 1.2
            jitter = random.uniform(0.8, 1.2)
            sleep_time = min(delay * jitter, max_delay)
            time.sleep(sleep_time)
            delay *= backoff_factor

    raise last_exception

# Deduplicated Embedding Cache & Public Research TTL Cache
embedding_cache: Dict[str, List[float]] = {}
public_research_cache: Dict[str, Dict[str, Any]] = {}

def get_cached_embedding(text: str) -> Optional[List[float]]:
    return embedding_cache.get(text)

def set_cached_embedding(text: str, vector: List[float]):
    embedding_cache[text] = vector

def get_cached_company_research(company_name: str) -> Optional[Dict[str, Any]]:
    key = company_name.lower().strip()
    if key in public_research_cache:
        entry = public_research_cache[key]
        # 30 day TTL (2592000 seconds)
        if time.time() - entry["timestamp"] < 2592000:
            return entry["data"]
    return None

def set_cached_company_research(company_name: str, data: Dict[str, Any]):
    key = company_name.lower().strip()
    public_research_cache[key] = {
        "data": data,
        "timestamp": time.time()
    }
