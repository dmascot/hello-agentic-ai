import asyncio

from adapters.tools.arithmetic import ArithmeticTool
from adapters.tools.executor import LocalToolExecutor
from adapters.tools.registry import ToolRegistry
from domain.tool_names import ARITHMETIC_TOOL_NAME


def test_local_tool_executor_runs_registered_tools() -> None:
    executor = LocalToolExecutor(ToolRegistry([ArithmeticTool()]))

    result = asyncio.run(
        executor.run(ARITHMETIC_TOOL_NAME, {"expression": "3 * (2 + 1)"})
    )

    assert result.ok is True
    assert result.data["value"] == 9


def test_local_tool_executor_rejects_unknown_tools() -> None:
    executor = LocalToolExecutor(ToolRegistry([ArithmeticTool()]))

    result = asyncio.run(executor.run("math.unknown", {"expression": "2 + 2"}))

    assert result.ok is False
    assert result.data["code"] == "unknown_tool"
    assert result.error == "Unknown tool: math.unknown"
