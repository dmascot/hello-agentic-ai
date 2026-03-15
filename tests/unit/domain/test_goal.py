from dataclasses import FrozenInstanceError

import pytest

from domain.goal import Goal


def test_goal_is_frozen() -> None:
    goal = Goal(description="solve", success_criteria="correct")

    with pytest.raises(FrozenInstanceError):
        goal.description = "explain"  # type: ignore
