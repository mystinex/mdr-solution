"""Bounded exponential backoff with jitter for transient delivery failures."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    max_attempts: int = 5
    base_delay_ms: int = 500
    max_delay_ms: int = 30_000
    jitter_ratio: float = 0.2


def compute_backoff_ms(
    attempt: int,
    policy: RetryPolicy,
    *,
    random_value: float | None = None,
) -> int:
    """Return the bounded backoff for ``attempt`` (1-based).

    ``random_value`` is a ``[0, 1)`` sample. When omitted, no jitter is applied;
    callers should pass ``random.random()`` in production.
    """

    if attempt < 1:
        raise ValueError("attempt must be >= 1")

    exponential: int = min(policy.max_delay_ms, policy.base_delay_ms * (2 ** (attempt - 1)))
    if random_value is None:
        return exponential

    if not 0.0 <= random_value <= 1.0:
        raise ValueError("random_value must be within [0, 1]")

    jitter: float = (random_value * 2.0 - 1.0) * policy.jitter_ratio * exponential
    return max(0, int(round(exponential + jitter)))
