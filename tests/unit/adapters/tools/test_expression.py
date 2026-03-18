import asyncio
import math

from adapters.tools.expression import ExpressionTool


def test_expression_tool_evaluates_composed_trig_expression() -> None:
    result = asyncio.run(
        ExpressionTool().run({"expression": "sin(90 degrees) + cos(90 degrees)"})
    )

    assert result.ok is True
    assert math.isclose(float(result.data["value"]), 1.0, rel_tol=0.0, abs_tol=1e-12)
    assert "normalized_expression" in result.data


def test_expression_tool_defaults_numeric_trig_calls_to_degrees() -> None:
    result = asyncio.run(ExpressionTool().run({"expression": "sin(90) + 1"}))

    assert result.ok is True
    assert math.isclose(float(result.data["value"]), 2.0, rel_tol=0.0, abs_tol=1e-12)


def test_expression_tool_treats_pi_values_as_radians() -> None:
    result = asyncio.run(ExpressionTool().run({"expression": "sin(pi/2) + cos(pi)"}))

    assert result.ok is True
    assert math.isclose(float(result.data["value"]), 0.0, rel_tol=0.0, abs_tol=1e-12)


def test_expression_tool_supports_extended_trig_functions() -> None:
    result = asyncio.run(ExpressionTool().run({"expression": "sec(60) + csc(pi/2) - cot(45)"}))

    assert result.ok is True
    assert math.isclose(float(result.data["value"]), 2.0, rel_tol=0.0, abs_tol=1e-12)


def test_expression_tool_rejects_undefined_extended_trig_value() -> None:
    result = asyncio.run(ExpressionTool().run({"expression": "sec(90) + 1"}))

    assert result.ok is False
    assert result.error == "sec is undefined for this input."


def test_expression_tool_rejects_invalid_trig_body() -> None:
    result = asyncio.run(ExpressionTool().run({"expression": "sin() + 1"}))

    assert result.ok is False
    assert result.error == "Trig value must not be empty."
