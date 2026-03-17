from adapters.tools.arithmetic import ArithmeticTool
from adapters.tools.registry import ToolRegistry


def test_tool_registry_returns_registered_tool() -> None:
    registry = ToolRegistry([ArithmeticTool()])

    tool = registry.get("math.arithmetic")

    assert tool is not None
    assert tool.name == "math.arithmetic"


def test_tool_registry_reports_missing_tool() -> None:
    registry = ToolRegistry([ArithmeticTool()])

    assert registry.get("math.unknown") is None
    assert registry.has("math.unknown") is False
