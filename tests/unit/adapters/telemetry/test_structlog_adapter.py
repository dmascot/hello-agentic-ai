from adapters.telemetry.structlog_adapter import StructlogTelemetry


class StubLogger:
    def __init__(self) -> None:
        self.bound_fields: dict[str, object] = {}
        self.events: list[tuple[str, dict[str, object]]] = []

    def bind(self, **fields: object) -> "StubLogger":
        self.bound_fields.update(fields)
        return self

    def info(self, event: str, **fields: object) -> None:
        self.events.append((event, fields))


def test_structlog_telemetry_binds_run_and_emits_events(monkeypatch) -> None:
    logger = StubLogger()

    monkeypatch.setattr(
        "adapters.telemetry.structlog_adapter.structlog.get_logger",
        lambda name: logger,
    )

    telemetry = StructlogTelemetry()
    telemetry.bind_run(run_id="run-123")
    telemetry.event("tool_started", tool="math.arithmetic")

    assert logger.bound_fields == {"run_id": "run-123"}
    assert logger.events == [("tool_started", {"tool": "math.arithmetic"})]
