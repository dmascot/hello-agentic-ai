import asyncio

from adapters.tools.arithmetic import ArithmeticTool


def test_arithmetic_tool_evaluates_supported_expression() -> None:
    result = asyncio.run(ArithmeticTool().run({"expression": "2 + 2 * 3"}))

    assert result.ok is True
    assert result.data == {"expression": "2 + 2 * 3", "value": 8}
    assert result.error is None


def test_arithmetic_tool_rejects_unsupported_characters() -> None:
    result = asyncio.run(ArithmeticTool().run({"expression": "__import__('os')"}))

    assert result.ok is False
    assert result.data["category"] == "validation_error"
    assert result.data["code"] == "bad_input"
    assert result.error == "Expression contains unsupported characters."


def test_arithmetic_tool_rejects_invalid_syntax() -> None:
    result = asyncio.run(ArithmeticTool().run({"expression": "2 +"}))

    assert result.ok is False
    assert result.error == "Expression is not valid arithmetic syntax."


def test_arithmetic_tool_rejects_division_by_zero() -> None:
    result = asyncio.run(ArithmeticTool().run({"expression": "1 / 0"}))

    assert result.ok is False
    assert result.error == "Division by zero is not allowed."
