import asyncio
from pathlib import Path

from adapters.llm.router import StaticLLMRouter
from adapters.planners.llm import LLMPlanner
from adapters.planners.math import MathPlanner
from domain.goal import Goal
from domain.observation import Observation
from domain.plan import Plan
from domain.tool import ToolContract
from domain.tool_names import (
    ARITHMETIC_TOOL_NAME,
    EQUATION_TOOL_NAME,
    EXPRESSION_TOOL_NAME,
    TRIG_TOOL_NAME,
)


class StubLLMClient:
    def __init__(self, response: str) -> None:
        self._response = response

    async def complete_json(self, *, system_prompt: str, user_prompt: str) -> str:
        assert "Allowed step kinds" in system_prompt
        assert "user_message" in user_prompt
        return self._response


class FailingFallbackPlanner:
    async def create_plan(
        self,
        goal: Goal,
        user_message: str,
        history: list[Observation],
    ) -> Plan:
        del goal
        del user_message
        del history
        raise ValueError("Fallback parser rejected the request.")


def test_llm_planner_converts_valid_structured_plan() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {"kind": "thought", "rationale": "Use arithmetic."},
                    {
                      "kind": "tool",
                      "rationale": "Compute deterministically.",
                      "tool_name": "math.arithmetic",
                      "tool_input": {"expression": "2 + 2"}
                    },
                    {"kind": "finish", "rationale": "Return result.", "final_message": "done"}
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME,),
        max_steps=4,
        debug=True,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "2 + 2",
            [],
        )
    )

    assert [step.kind for step in plan.steps] == ["thought", "tool", "finish"]
    assert plan.steps[1].tool_call is not None
    assert plan.steps[1].tool_call.tool_name == ARITHMETIC_TOOL_NAME
    assert planner.planning_metadata()["planner"] == "llm"
    assert planner.planning_metadata()["fallback"] is False
    assert planner.planning_metadata()["validated_plan"]
    assert planner.planning_metadata()["raw_response"]


def test_llm_planner_accepts_equation_tool_plan() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.equation",
                      "tool_input": {"query": "solve x + 2 = 5"}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME, EQUATION_TOOL_NAME),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "solve x + 2 = 5",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == EQUATION_TOOL_NAME
    assert plan.steps[0].tool_call.tool_input == {"query": "solve x + 2 = 5"}


def test_llm_planner_falls_back_on_malformed_json() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(default_client=StubLLMClient("not json")),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME,),
        max_steps=4,
        debug=True,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "2 + 2",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == ARITHMETIC_TOOL_NAME
    assert planner.planning_metadata()["fallback"] is True
    assert planner.planning_metadata()["raw_response"] == "not json"


def test_llm_planner_falls_back_on_disallowed_tool() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.vector",
                      "tool_input": {"operation": "norm", "vectors": [[3, 4]]}
                    },
                    {"kind": "finish", "final_message": "done"}
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME,),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "2 + 2",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == ARITHMETIC_TOOL_NAME
    assert planner.planning_metadata()["fallback"] is True


def test_llm_planner_falls_back_on_multiple_tool_steps() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.trig",
                      "tool_input": {"function": "cos", "value": 90, "mode": "degrees"}
                    },
                    {
                      "kind": "tool",
                      "tool_name": "math.expression",
                      "tool_input": {"expression": "cos(90) + sin(pi/2)"}
                    },
                    {"kind": "finish", "final_message": "done"}
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME, EXPRESSION_TOOL_NAME, "math.trig"),
        max_steps=6,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "cos(90) + sin(pi/2)",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == EXPRESSION_TOOL_NAME
    assert planner.planning_metadata()["fallback"] is True


def test_llm_planner_falls_back_when_tool_does_not_match_deterministic_route() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.trig",
                      "tool_input": {"function": "cos", "value": 90, "mode": "degrees"}
                    },
                    {"kind": "finish", "final_message": "done"}
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME, EXPRESSION_TOOL_NAME, "math.trig"),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "cos(90) + sin(pi/2)",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == EXPRESSION_TOOL_NAME
    assert planner.planning_metadata()["fallback"] is True


def test_llm_planner_falls_back_on_extra_expression_tool_fields() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.expression",
                      "tool_input": {"expression": "sin(90) + cos(180)", "mode": "degrees"}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME, EXPRESSION_TOOL_NAME, "math.trig"),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "sin(90) + cos(180)",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == EXPRESSION_TOOL_NAME
    assert planner.planning_metadata()["fallback"] is True


def test_llm_planner_normalizes_caret_exponent_for_arithmetic() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.arithmetic",
                      "tool_input": {"expression": "7^3"}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME,),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "what is cube of 7 to the power of 3",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_input == {"expression": "7**3"}


def test_llm_planner_normalizes_symbolic_trig_value() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.trig",
                      "tool_input": {"function": "sin", "value": "pi/2", "mode": "radians"}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME, EXPRESSION_TOOL_NAME, "math.trig"),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "sin(pi/2)",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == "math.trig"
    assert plan.steps[0].tool_call.tool_input == {
        "function": "sin",
        "value": 1.5707963267948966,
        "mode": "radians",
    }
    assert planner.planning_metadata()["fallback"] is False


def test_llm_planner_normalizes_symbolic_trig_value_with_implicit_pi_multiplication() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.trig",
                      "tool_input": {"function": "cos", "value": "2pi", "mode": "radians"}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME, EXPRESSION_TOOL_NAME, "math.trig"),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "cos(2pi)",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == "math.trig"
    assert plan.steps[0].tool_call.tool_input == {
        "function": "cos",
        "value": 6.283185307179586,
        "mode": "radians",
    }
    assert planner.planning_metadata()["fallback"] is False


def test_llm_planner_returns_safe_finish_plan_when_fallback_planner_raises() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(default_client=StubLLMClient("not json")),
        fallback_planner=FailingFallbackPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME,),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "cos(2bad)",
            [],
        )
    )

    assert len(plan.steps) == 1
    assert plan.steps[0].kind == "finish"
    assert plan.steps[0].final_message == "Fallback parser rejected the request."
    assert planner.planning_metadata()["fallback"] is True


def test_llm_planner_allows_expression_as_safe_alternative_to_standalone_trig() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.expression",
                      "tool_input": {"expression": "cos(2*pi)"}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME, EXPRESSION_TOOL_NAME, "math.trig"),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "cos(2pi)",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == EXPRESSION_TOOL_NAME
    assert planner.planning_metadata()["fallback"] is False


def test_llm_planner_loads_prompt_by_name_from_text_file(tmp_path: Path) -> None:
    prompt_dir = tmp_path / "prompts"
    prompt_dir.mkdir()
    (prompt_dir / "custom.txt").write_text(
        "Allowed step kinds are exactly: `thought`, `tool`, `finish`. "
        "Allowed tool names are exactly: $tools. "
        "Keep the plan within $max_steps steps.",
        encoding="utf-8",
    )

    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.arithmetic",
                      "tool_input": {"expression": "2 + 2"}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME,),
        max_steps=4,
        prompt_name="custom",
        prompt_dir=prompt_dir,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "2 + 2",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == ARITHMETIC_TOOL_NAME


def test_llm_planner_allows_valid_tool_plan_when_fallback_is_unsupported_finish_only() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.expression",
                      "tool_input": {"expression": "cos(pi/4) + 2"}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME, EXPRESSION_TOOL_NAME, TRIG_TOOL_NAME),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "what is cos pi/4 plus 2",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == EXPRESSION_TOOL_NAME
    assert planner.planning_metadata()["fallback"] is False


def test_llm_planner_accepts_bounded_multi_step_plan_with_intermediate_reference() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.vector",
                      "tool_input": {"operation": "normalize", "vector": [7, 9, 19]}
                    },
                    {
                      "kind": "tool",
                      "tool_name": "math.vector",
                      "tool_input": {
                        "operation": "multiply_scalar",
                        "vectors": [{"$ref": "step0.value"}],
                        "scalar": 2
                      }
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(
            ARITHMETIC_TOOL_NAME,
            EXPRESSION_TOOL_NAME,
            TRIG_TOOL_NAME,
            "math.vector",
        ),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "normalize vector [7, 9, 19] then scale it by 2",
            [],
        )
    )

    assert [step.kind for step in plan.steps] == ["tool", "tool"]
    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_input == {
        "operation": "normalize",
        "vectors": [[7, 9, 19]],
    }
    assert plan.steps[1].tool_call is not None
    assert plan.steps[1].tool_call.tool_input == {
        "operation": "scalar_mul",
        "vectors": [{"$ref": "step0.value"}],
        "scalar": 2,
    }
    assert planner.planning_metadata()["fallback"] is False


def test_llm_planner_normalizes_vector_norm_to_magnitude() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.vector",
                      "tool_input": {"operation": "norm", "vectors": [[3, 4]]}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(
            ARITHMETIC_TOOL_NAME,
            EXPRESSION_TOOL_NAME,
            TRIG_TOOL_NAME,
            "math.vector",
        ),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "vector norm [3, 4]",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_input == {
        "operation": "magnitude",
        "vectors": [[3, 4]],
    }


def test_llm_planner_accepts_mcp_tool_when_input_matches_discovered_contract() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "mcp.math.square",
                      "tool_input": {"value": 7}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME, "mcp.math.square"),
        tool_contracts={
            "mcp.math.square": ToolContract(
                required=("value",),
                properties={"value": "float"},
            )
        },
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "square 7",
            [],
        )
    )

    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == "mcp.math.square"
    assert plan.steps[0].tool_call.tool_input == {"value": 7}
    assert planner.planning_metadata()["fallback"] is False


def test_llm_planner_rejects_mcp_square_for_square_root_request() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "mcp.math.square",
                      "tool_input": {"value": 99}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(ARITHMETIC_TOOL_NAME, "mcp.math.square"),
        tool_contracts={
            "mcp.math.square": ToolContract(
                required=("value",),
                properties={"value": "float"},
            )
        },
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "what is square root of 99",
            [],
        )
    )

    assert planner.planning_metadata()["fallback"] is True
    assert plan.steps[0].kind == "finish"


def test_llm_planner_rejects_vector_normalize_for_magnitude_request() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.vector",
                      "tool_input": {"operation": "normalize", "vectors": [[3, 4]]}
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(
            ARITHMETIC_TOOL_NAME,
            EXPRESSION_TOOL_NAME,
            TRIG_TOOL_NAME,
            "math.vector",
        ),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "what is the magnitude of vector [3, 4]",
            [],
        )
    )

    assert planner.planning_metadata()["fallback"] is True
    assert plan.steps[0].kind == "finish"


def test_llm_planner_rejects_forward_intermediate_reference() -> None:
    planner = LLMPlanner(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "steps": [
                    {
                      "kind": "tool",
                      "tool_name": "math.vector",
                      "tool_input": {
                        "operation": "scalar_mul",
                        "vectors": [{"$ref": "step1.value"}],
                        "scalar": 2
                      }
                    }
                  ]
                }
                """
            )
        ),
        fallback_planner=MathPlanner(),
        allowlisted_tools=(
            ARITHMETIC_TOOL_NAME,
            EXPRESSION_TOOL_NAME,
            TRIG_TOOL_NAME,
            "math.vector",
        ),
        max_steps=4,
    )

    plan = asyncio.run(
        planner.create_plan(
            Goal(description="solve", success_criteria="be correct"),
            "normalize vector [7, 9, 19] then scale it by 2",
            [],
        )
    )

    assert planner.planning_metadata()["fallback"] is True
    assert plan.steps[0].tool_call is not None
    assert plan.steps[0].tool_call.tool_name == "math.vector"
