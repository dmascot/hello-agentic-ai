from application.policies.retry import RetryPolicy


def test_retry_policy_allows_retry_for_retryable_reason_within_budget() -> None:
    policy = RetryPolicy(max_retries=1)

    assert policy.allows_retry(reason="invalid_result", attempt=1) is True


def test_retry_policy_rejects_retry_after_budget_is_exhausted() -> None:
    policy = RetryPolicy(max_retries=1)

    assert policy.allows_retry(reason="invalid_result", attempt=2) is False


def test_retry_policy_rejects_non_retryable_reason() -> None:
    policy = RetryPolicy(max_retries=3)

    assert policy.allows_retry(reason="tool_failed", attempt=1) is False
