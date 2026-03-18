from dataclasses import dataclass, field


@dataclass(frozen=True)
class RetryPolicy:
    max_retries: int = 0
    retryable_reasons: tuple[str, ...] = field(
        default=(
            "invalid_result",
            "missing_observation",
            "unexpected_observation",
            "planner_invalid_plan",
        )
    )

    def allows_retry(self, *, reason: str | None, attempt: int) -> bool:
        if reason is None:
            return False
        return reason in self.retryable_reasons and attempt <= self.max_retries
