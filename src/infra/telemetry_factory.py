from adapters.telemetry.composite import CompositeTelemetry
from adapters.telemetry.prometheus_adapter import PrometheusTelemetry
from adapters.telemetry.structlog_adapter import StructlogTelemetry
from application.ports.telemetry import Telemetry
from infra.settings import Settings


def build_telemetry(settings: Settings) -> Telemetry | None:
    if settings.telemetry_backend == "none":
        return None
    if settings.telemetry_backend == "default":
        return CompositeTelemetry([StructlogTelemetry(), PrometheusTelemetry()])
    return None
