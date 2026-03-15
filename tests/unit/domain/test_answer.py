from dataclasses import FrozenInstanceError

import pytest

from domain.answer import Answer


def test_answer_is_frozen() -> None:
    answer = Answer(text="4")

    with pytest.raises(FrozenInstanceError):
        answer.text = "5"  # type: ignore


def test_answer_metadata_uses_independent_dicts() -> None:
    first = Answer(text="4")
    second = Answer(text="5")

    first.metadata["source"] = "tool"

    assert second.metadata == {}
