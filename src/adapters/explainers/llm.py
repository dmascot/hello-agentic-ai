import json
from pathlib import Path
from string import Template

from pydantic import BaseModel, ConfigDict, ValidationError

from application.ports.llm_router import LLMRouter
from application.ports.retriever import Retriever
from application.ports.runtime import AgentResult
from domain.document import Document
from domain.observation import Observation


class ExplanationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    explanation: str
    citations: list[str] = []


class LLMExplainer:
    def __init__(
        self,
        *,
        router: LLMRouter,
        retriever: Retriever | None = None,
        retrieval_top_k: int = 3,
        prompt_name: str = "default",
        prompt_dir: Path | None = None,
        debug: bool = False,
    ) -> None:
        self._router = router
        self._retriever = retriever
        self._retrieval_top_k = retrieval_top_k
        self._prompt_name = prompt_name
        self._prompt_dir = prompt_dir or Path(__file__).with_name("prompts")
        self._debug = debug
        self._last_metadata: dict[str, object] = {"explainer": "llm", "fallback": False}

    async def explain(self, *, user_message: str, result: AgentResult) -> str | None:
        client = self._router.client_for(task="explanation")
        raw_response = ""
        documents = await self._retrieve_documents(user_message)
        try:
            raw_response = await client.complete_json(
                system_prompt=self._system_prompt(),
                user_prompt=self._user_prompt(
                    user_message=user_message,
                    result=result,
                    documents=documents,
                ),
            )
            parsed = ExplanationResponse.model_validate_json(raw_response)
            explanation = parsed.explanation.strip()
            if not explanation:
                raise ValueError("Explanation must not be empty.")
            self._last_metadata = {"explainer": "llm", "fallback": False}
            if parsed.citations:
                self._last_metadata["citations"] = parsed.citations
            if documents:
                self._last_metadata["retrieved_documents"] = [
                    {"doc_id": document.doc_id, "title": document.title, "source": document.source}
                    for document in documents
                ]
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

    def _user_prompt(
        self,
        *,
        user_message: str,
        result: AgentResult,
        documents: list[Document],
    ) -> str:
        return json.dumps(
            {
                "user_message": user_message,
                "final_answer": result.final_message,
                "reflection": result.reflection,
                "tool_results": self._tool_results(result.observations),
                "retrieved_documents": [
                    {
                        "doc_id": document.doc_id,
                        "title": document.title,
                        "content": document.content,
                        "source": document.source,
                    }
                    for document in documents
                ],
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

    async def _retrieve_documents(self, user_message: str) -> list[Document]:
        if self._retriever is None:
            return []
        return await self._retriever.retrieve(query=user_message, top_k=self._retrieval_top_k)
