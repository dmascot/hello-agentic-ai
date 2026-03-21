from application.ports.runtime import AgentResult
from domain.agent_state import AgentState
from domain.observation import Observation
from infra.cli import CliArgs
from infra.main import main


def test_main_is_importable() -> None:
    assert callable(main)


class StubRuntime:
    async def run(
        self,
        *,
        goal,
        user_message: str,
        state: AgentState | None = None,
        memory_namespace: str | None = None,
    ) -> AgentResult:
        del goal, user_message, state, memory_namespace
        return AgentResult(
            final_message="4",
            reflection={"status": "success", "final_message": "4", "value": 4},
            observations=[
                Observation(
                    event="planner_decision",
                    data={"planner": "llm", "fallback": False},
                ),
                Observation(
                    event="tool_result",
                    data={
                        "tool_name": "math.arithmetic",
                        "tool_input": {"expression": "2 + 2"},
                        "ok": True,
                        "value": 4,
                    },
                ),
            ],
            state=AgentState(last_answer="4"),
        )


class StubExplainer:
    async def explain(self, *, user_message: str, result: AgentResult) -> str | None:
        del user_message, result
        return "2 plus 2 equals 4."

    def explanation_metadata(self) -> dict[str, object]:
        return {"explainer": "llm", "fallback": False}


def test_main_prints_answer_and_explanation(monkeypatch, capsys) -> None:
    monkeypatch.setattr("infra.main.Settings", lambda: type(
        "StubSettings",
        (),
        {
            "log_level": "INFO",
            "max_retries": 1,
            "session_memory_size": 4,
            "memory_backend": "none",
            "memory_retrieval_limit": 3,
            "memory_namespace": "default",
            "mcp_backend": "none",
            "llm_provider": "ollama",
            "llm_debug": False,
        },
    )())
    monkeypatch.setattr("infra.main.configure_logging", lambda log_level: None)
    monkeypatch.setattr(
        "infra.main.parse_args",
        lambda: CliArgs(user_message="2 + 2", explain=True, session=False),
    )
    monkeypatch.setattr("infra.main.ToolRegistry", lambda tools: object())
    monkeypatch.setattr("infra.main.LocalToolExecutor", lambda registry: object())
    monkeypatch.setattr("infra.main.ArithmeticTool", lambda: object())
    monkeypatch.setattr("infra.main.ExpressionTool", lambda: object())
    monkeypatch.setattr("infra.main.TrigTool", lambda: object())
    monkeypatch.setattr("infra.main.VectorTool", lambda: object())
    monkeypatch.setattr(
        "infra.main.build_planner",
        lambda settings, extra_tool_names=(), extra_tool_contracts=None: object(),
    )
    monkeypatch.setattr("infra.main.build_explainer", lambda settings: StubExplainer())
    monkeypatch.setattr("infra.main.build_memory_store", lambda settings: None)
    monkeypatch.setattr("infra.main.build_mcp_client", lambda settings: None)
    monkeypatch.setattr("infra.main.MathResultReflector", lambda: object())
    monkeypatch.setattr("infra.main.RetryPolicy", lambda max_retries: object())
    monkeypatch.setattr("infra.main.AgentRuntime", lambda **kwargs: StubRuntime())

    main()

    captured = capsys.readouterr()
    assert captured.out == "4\n\n2 plus 2 equals 4.\n"
    assert "[planner=llm fallback=no]" in captured.err
    assert "[explainer=llm fallback=no]" in captured.err


def test_main_session_mode_reuses_state(monkeypatch, capsys) -> None:
    seen_states: list[AgentState | None] = []

    class SessionRuntime:
        async def run(
            self,
            *,
            goal,
            user_message: str,
            state: AgentState | None = None,
            memory_namespace: str | None = None,
        ) -> AgentResult:
            del goal, memory_namespace
            seen_states.append(state)
            next_state = AgentState(last_answer=user_message)
            return AgentResult(
                final_message=f"answer:{user_message}",
                reflection={"status": "success", "final_message": f"answer:{user_message}"},
                observations=[],
                state=next_state,
            )

    monkeypatch.setattr("infra.main.Settings", lambda: type(
        "StubSettings",
        (),
        {
            "log_level": "INFO",
            "max_retries": 1,
            "session_memory_size": 4,
            "memory_backend": "none",
            "memory_retrieval_limit": 3,
            "memory_namespace": "default",
            "mcp_backend": "none",
            "llm_provider": "none",
            "llm_debug": False,
        },
    )())
    monkeypatch.setattr("infra.main.configure_logging", lambda log_level: None)
    monkeypatch.setattr(
        "infra.main.parse_args",
        lambda: CliArgs(user_message="first", explain=False, session=True),
    )
    monkeypatch.setattr("infra.main.ToolRegistry", lambda tools: object())
    monkeypatch.setattr("infra.main.LocalToolExecutor", lambda registry: object())
    monkeypatch.setattr("infra.main.ArithmeticTool", lambda: object())
    monkeypatch.setattr("infra.main.ExpressionTool", lambda: object())
    monkeypatch.setattr("infra.main.TrigTool", lambda: object())
    monkeypatch.setattr("infra.main.VectorTool", lambda: object())
    monkeypatch.setattr(
        "infra.main.build_planner",
        lambda settings, extra_tool_names=(), extra_tool_contracts=None: object(),
    )
    monkeypatch.setattr("infra.main.build_explainer", lambda settings: None)
    monkeypatch.setattr("infra.main.build_memory_store", lambda settings: None)
    monkeypatch.setattr("infra.main.build_mcp_client", lambda settings: None)
    monkeypatch.setattr("infra.main.MathResultReflector", lambda: object())
    monkeypatch.setattr("infra.main.RetryPolicy", lambda max_retries: object())
    monkeypatch.setattr("infra.main.AgentRuntime", lambda **kwargs: SessionRuntime())

    inputs = iter(["second", "quit"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))

    main()

    captured = capsys.readouterr()
    assert "answer:first" in captured.out
    assert "answer:second" in captured.out
    assert seen_states[0] is None
    assert seen_states[1] is not None
    assert seen_states[1].last_answer == "first"
