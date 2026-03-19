from application.ports.runtime import AgentResult
from domain.observation import Observation
from infra.cli import CliArgs
from infra.main import main


def test_main_is_importable() -> None:
    assert callable(main)


class StubRuntime:
    async def run(self, *, goal, user_message: str) -> AgentResult:
        del goal, user_message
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
        {"log_level": "INFO", "max_retries": 1, "llm_provider": "ollama", "llm_debug": False},
    )())
    monkeypatch.setattr("infra.main.configure_logging", lambda log_level: None)
    monkeypatch.setattr(
        "infra.main.parse_args",
        lambda: CliArgs(user_message="2 + 2", explain=True),
    )
    monkeypatch.setattr("infra.main.ToolRegistry", lambda tools: object())
    monkeypatch.setattr("infra.main.LocalToolExecutor", lambda registry: object())
    monkeypatch.setattr("infra.main.ArithmeticTool", lambda: object())
    monkeypatch.setattr("infra.main.ExpressionTool", lambda: object())
    monkeypatch.setattr("infra.main.TrigTool", lambda: object())
    monkeypatch.setattr("infra.main.VectorTool", lambda: object())
    monkeypatch.setattr("infra.main.build_planner", lambda settings: object())
    monkeypatch.setattr("infra.main.build_explainer", lambda settings: StubExplainer())
    monkeypatch.setattr("infra.main.MathResultReflector", lambda: object())
    monkeypatch.setattr("infra.main.RetryPolicy", lambda max_retries: object())
    monkeypatch.setattr("infra.main.AgentRuntime", lambda **kwargs: StubRuntime())

    main()

    captured = capsys.readouterr()
    assert captured.out == "4\n\n2 plus 2 equals 4.\n"
    assert "[planner=llm fallback=no]" in captured.err
    assert "[explainer=llm fallback=no]" in captured.err
