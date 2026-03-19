from dataclasses import dataclass
from typing import Any, Literal


@dataclass(frozen=True)
class ToolCall:
    tool_name: str
    tool_input: dict[str, Any]


@dataclass(frozen=True)
class PlanStep:
    kind: Literal["thought", "tool", "finish"]
    rationale: str = ""
    tool_call: ToolCall | None = None
    final_message: str | None = None


@dataclass(frozen=True)
class Plan:
    steps: list[PlanStep]
