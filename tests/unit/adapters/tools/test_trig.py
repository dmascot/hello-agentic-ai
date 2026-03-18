import asyncio
import math

from adapters.tools.trig import TrigTool


def test_trig_tool_evaluates_sine_in_degrees() -> None:
    result = asyncio.run(
        TrigTool().run({"function": "sin", "value": 90, "mode": "degrees"})
    )

    assert result.ok is True
    assert math.isclose(result.data["value"], 1.0, rel_tol=0.0, abs_tol=1e-12)
    assert result.data["value_kind"] == "scalar"


def test_trig_tool_requires_explicit_mode() -> None:
    result = asyncio.run(TrigTool().run({"function": "sin", "value": 90}))

    assert result.ok is False
    assert result.data["category"] == "validation_error"
    assert result.error == "Invalid trig tool input."
