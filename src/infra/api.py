from dataclasses import asdict
from typing import Any

from fastapi import FastAPI, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from adapters.telemetry.prometheus_adapter import render_metrics
from domain.goal import Goal
from infra.logging import configure_logging
from infra.runtime_factory import build_runtime_components_async
from infra.settings import Settings


class SolveRequest(BaseModel):
    user_message: str = Field(min_length=1)
    explain: bool = False


class SolveResponse(BaseModel):
    final_message: str
    explanation: str | None = None
    citations: list[str] = Field(default_factory=list)
    reflection: dict[str, Any] | None = None
    observations: list[dict[str, Any]] | None = None
    state: dict[str, Any] | None = None


def create_app(settings: Settings | None = None) -> FastAPI:
    active_settings = settings or Settings()
    configure_logging(active_settings.log_level)
    app = FastAPI(title="Math Tutor Agent", version="0.1.0")

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/metrics")
    async def metrics() -> PlainTextResponse:
        body, content_type = render_metrics()
        return PlainTextResponse(body.decode("utf-8"), media_type=content_type)

    @app.post("/solve", response_model=SolveResponse, response_model_exclude_none=True)
    async def solve(
        request: SolveRequest,
        debug: bool = Query(default=False),
    ) -> SolveResponse:
        components = await build_runtime_components_async(
            active_settings,
            explain=request.explain,
        )
        result = await components.runtime.run(
            goal=Goal(
                description="Solve the user's arithmetic question.",
                success_criteria="Return the correct numeric result or a validation error.",
            ),
            user_message=request.user_message,
            memory_namespace=(
                active_settings.memory_namespace if components.memory_store is not None else None
            ),
        )
        explanation = None
        citations: list[str] = []
        if components.explainer is not None:
            explanation = await components.explainer.explain(
                user_message=request.user_message,
                result=result,
            )
            metadata = components.explainer.explanation_metadata()
            citations = [str(citation) for citation in metadata.get("citations", [])]
        return SolveResponse(
            final_message=result.final_message,
            explanation=explanation,
            citations=citations,
            reflection=result.reflection if debug else None,
            observations=(
                [{"event": ob.event, "data": ob.data} for ob in result.observations]
                if debug
                else None
            ),
            state=asdict(result.state) if debug else None,
        )

    return app


app = create_app()
