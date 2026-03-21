from fastapi.testclient import TestClient

from infra.api import create_app
from infra.settings import Settings


def test_api_healthcheck_returns_ok() -> None:
    client = TestClient(create_app(Settings(telemetry_backend="none")))

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_api_solve_returns_result_payload() -> None:
    client = TestClient(
        create_app(
            Settings(
                telemetry_backend="none",
                llm_provider="none",
            )
        )
    )

    response = client.post("/solve", json={"user_message": "2 + 2", "explain": False})

    assert response.status_code == 200
    body = response.json()
    assert body["final_message"] == "4"
    assert body["citations"] == []
    assert "reflection" not in body
    assert "observations" not in body
    assert "state" not in body


def test_api_solve_debug_mode_returns_internal_execution_fields() -> None:
    client = TestClient(
        create_app(
            Settings(
                telemetry_backend="none",
                llm_provider="none",
            )
        )
    )

    response = client.post("/solve?debug=true", json={"user_message": "2 + 2", "explain": False})

    assert response.status_code == 200
    body = response.json()
    assert body["final_message"] == "4"
    assert body["reflection"]["status"] == "success"
    assert isinstance(body["observations"], list)
    assert isinstance(body["state"], dict)


def test_api_metrics_endpoint_returns_prometheus_text() -> None:
    client = TestClient(create_app(Settings()))

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "agent_runs_total" in response.text
