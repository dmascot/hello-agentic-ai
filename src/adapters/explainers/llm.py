import json
from pathlib import Path
from string import Template

from pydantic import BaseModel, ConfigDict, ValidationError

from application.ports.llm_router import LLMRouter
from application.ports.runtime import AgentResult
from domain.observation import Observation


class ExplanationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    explanation: str


class LLMExplainer:
    def __init__(
        self,
        *,
        router: LLMRouter,
        prompt_name: str = "default",
        prompt_dir: Path | None = None,
        debug: bool = False,
    ) -> None:
        self._router = router
        self._prompt_name = prompt_name
        self._prompt_dir = prompt_dir or Path(__file__).with_name("prompts")
        self._debug = debug
        self._last_metadata: dict[str, object] = {"explainer": "llm", "fallback": False}

    async def explain(self, *, user_message: str, result: AgentResult) -> str | None:
        client = self._router.client_for(task="explanation")
        raw_response = ""
        try:
            raw_response = await client.complete_json(
                system_prompt=self._system_prompt(),
                user_prompt=self._user_prompt(user_message=user_message, result=result),
            )
            parsed = ExplanationResponse.model_validate_json(raw_response)
            explanation = parsed.explanation.strip()
            if not explanation:
                raise ValueError("Explanation must not be empty.")
            self._last_metadata = {"explainer": "llm", "fallback": False}
            if self._debug:
                self._last_metadata["raw_response"] = raw_response
                self._last_metadata["explanation"] = explanation
            return explanation
        except (RuntimeError, ValidationError, ValueError, json.JSONDecodeError) as exc:
            self._last_metadata = {
                "explainer": "llm",
                "fallback": True,
                "fallback_reason": exc.__class__.__name__,
                "fallback_error": str(exc),
            }
            if self._debug:
                self._last_metadata["raw_response"] = raw_response
            return None

    def explanation_metadata(self) -> dict[str, object]:
        return dict(self._last_metadata)

    def _system_prompt(self) -> str:
        template = self._load_prompt_template()
        return template.safe_substitute()

    def _load_prompt_template(self) -> Template:
        prompt_path = self._prompt_dir / f"{self._prompt_name}.txt"
        try:
            prompt_text = prompt_path.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise RuntimeError(
                f"LLM explainer prompt `{self._prompt_name}` was not found."
            ) from exc
        return Template(prompt_text)

    def _user_prompt(self, *, user_message: str, result: AgentResult) -> str:
        return json.dumps(
            {
                "user_message": user_message,
                "final_answer": result.final_message,
                "reflection": result.reflection,
                "tool_results": self._tool_results(result.observations),
            }
        )

    def _tool_results(self, observations: list[Observation]) -> list[dict]:
        return [
            {
                "tool_name": observation.data.get("tool_name"),
                "tool_input": observation.data.get("tool_input"),
                "ok": observation.data.get("ok"),
                "value": observation.data.get("value"),
                "error": observation.data.get("error"),
                "category": observation.data.get("category"),
                "code": observation.data.get("code"),
            }
            for observation in observations
            if observation.event == "tool_result"
        ]
