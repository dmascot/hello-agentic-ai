from adapters.tools.arithmetic import ArithmeticTool
from adapters.tools.registry import ToolRegistry
from domain.tool_names import ARITHMETIC_TOOL_NAME


def test_tool_registry_returns_registered_tool() -> None:
    registry = ToolRegistry([ArithmeticTool()])

    tool = registry.get(ARITHMETIC_TOOL_NAME)

    assert tool is not None
    assert tool.name == ARITHMETIC_TOOL_NAME


def test_tool_registry_reports_missing_tool() -> None:
    registry = ToolRegistry([ArithmeticTool()])

    assert registry.get("math.unknown") is None
    assert registry.has("math.unknown") is False
