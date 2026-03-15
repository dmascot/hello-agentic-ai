from dataclasses import FrozenInstanceError

import pytest

from domain.error import ErrorDetail


def test_error_detail_is_frozen() -> None:
    error = ErrorDetail(category="validation_error", code="bad_input", message="invalid")

    with pytest.raises(FrozenInstanceError):
        error.message = "other"  # type: ignore


def test_error_detail_details_uses_independent_dicts() -> None:
    first = ErrorDetail(category="validation_error", code="bad_input", message="invalid")
    second = ErrorDetail(category="validation_error", code="bad_input", message="invalid")

    first.details["field"] = "expression"

    assert second.details == {}
