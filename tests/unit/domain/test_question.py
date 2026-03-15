from dataclasses import FrozenInstanceError

import pytest

from domain.question import Question


def test_question_is_frozen() -> None:
    question = Question(text="2 + 2")

    with pytest.raises(FrozenInstanceError):
        question.text = "3 + 3"  # type: ignore
