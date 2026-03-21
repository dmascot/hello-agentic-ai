from application.ports.telemetry import Telemetry


class CompositeTelemetry:
    def __init__(self, sinks: list[Telemetry]) -> None:
        self._sinks = sinks

    def bind_run(self, *, run_id: str) -> None:
        for sink in self._sinks:
            sink.bind_run(run_id=run_id)

    def event(self, name: str, **fields: object) -> None:
        for sink in self._sinks:
            sink.event(name, **fields)
