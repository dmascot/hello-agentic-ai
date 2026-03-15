from dataclasses import FrozenInstanceError

import pytest

from domain.observation import Observation


def test_observation_is_frozen() -> None:
    observation = Observation(event="tool_result", data={"ok": True})

    with pytest.raises(FrozenInstanceError):
        observation.event = "other"  # type: ignore
