"""Structlog-based telemetry adapter."""

import structlog


# Adapter for the driven `Telemetry` port defined in `src/application/ports/telemetry.py`.
class StructlogTelemetry:
    def __init__(self) -> None:
        self._logger = structlog.get_logger("math_tutor_agent")

    def bind_run(self, *, run_id: str) -> None:
        self._logger = self._logger.bind(run_id=run_id)

    def event(self, name: str, **fields: object) -> None:
        self._logger.info(name, **fields)
