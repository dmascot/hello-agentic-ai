from infra.logging import configure_logging


def test_configure_logging_runs_without_error() -> None:
    configure_logging("INFO")
