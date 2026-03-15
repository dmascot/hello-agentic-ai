from typing import Protocol


# Driven port: implemented by telemetry adapters and called by the application.
class Telemetry(Protocol):
    def bind_run(self, *, run_id: str) -> None: ...

    def event(self, name: str, **fields: object) -> None: ...
