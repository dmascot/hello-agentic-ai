from dataclasses import dataclass


@dataclass(frozen=True)
class RetryPolicy:
    max_retries: int = 0

