import asyncio

from adapters.tools.arithmetic import ArithmeticTool
from adapters.tools.executor import LocalToolExecutor
from adapters.tools.registry import ToolRegistry
from domain.tool import ToolResult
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


def test_local_tool_executor_returns_timeout_error_when_tool_takes_too_long() -> None:
    class SlowTool:
        name = "math.slow"
        description = "Slow tool"
        contract = object()

        async def run(self, args):
            del args
            await asyncio.sleep(0.01)
            return ToolResult(ok=True, data={"value": 1})

    executor = LocalToolExecutor(ToolRegistry([SlowTool()]), timeout_seconds=0.001)

    result = asyncio.run(executor.run("math.slow", {}))

    assert result.ok is False
    assert result.data["code"] == "tool_timeout"
    assert result.data["retryable"] is True
