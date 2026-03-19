from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ToolSnapshot:
    tool_name: str
    tool_input: dict[str, Any]
    value: Any


@dataclass(frozen=True)
class AgentState:
    recent_questions: list[str] = field(default_factory=list)
    recent_tool_results: list[ToolSnapshot] = field(default_factory=list)
    last_answer: str | None = None
    last_tool_name: str | None = None
    last_tool_input: dict[str, Any] | None = None
    last_value: Any = None
    preferences: dict[str, str] = field(default_factory=dict)
