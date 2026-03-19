import asyncio

from adapters.explainers.llm import LLMExplainer
from adapters.llm.router import StaticLLMRouter
from application.ports.runtime import AgentResult
from domain.document import Document
from domain.observation import Observation


class StubLLMClient:
    def __init__(self, response: str) -> None:
        self._response = response

    async def complete_json(self, *, system_prompt: str, user_prompt: str) -> str:
        assert "Return strict JSON only" in system_prompt
        assert "final_answer" in user_prompt
        return self._response


class StubRetriever:
    async def retrieve(self, *, query: str, top_k: int) -> list[Document]:
        assert query
        assert top_k == 2
        return [
            Document(
                doc_id="vector_notes",
                title="Vector Notes",
                content="Magnitude is sqrt(x^2 + y^2 + ...).",
                source="docs/retrieval/vector_notes.md",
            )
        ]


def build_result() -> AgentResult:
    return AgentResult(
        final_message="4",
        reflection={"status": "success", "final_message": "4", "value": 4},
        observations=[
            Observation(
                event="tool_result",
                data={
                    "tool_name": "math.arithmetic",
                    "tool_input": {"expression": "2 + 2"},
                    "ok": True,
                    "value": 4,
                },
            )
        ],
    )


def test_llm_explainer_returns_explanation_text() -> None:
    explainer = LLMExplainer(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                '{"explanation":"2 plus 2 equals 4.","citations":[]}'
            )
        ),
    )

    explanation = asyncio.run(explainer.explain(user_message="2 + 2", result=build_result()))

    assert explanation == "2 plus 2 equals 4."
    assert explainer.explanation_metadata()["fallback"] is False


def test_llm_explainer_falls_back_on_invalid_json() -> None:
    explainer = LLMExplainer(
        router=StaticLLMRouter(
            default_client=StubLLMClient("not json")
        ),
        debug=True,
    )

    explanation = asyncio.run(explainer.explain(user_message="2 + 2", result=build_result()))

    assert explanation is None
    assert explainer.explanation_metadata()["fallback"] is True
    assert explainer.explanation_metadata()["raw_response"] == "not json"


def test_llm_explainer_includes_retrieved_document_citations() -> None:
    explainer = LLMExplainer(
        router=StaticLLMRouter(
            default_client=StubLLMClient(
                """
                {
                  "explanation": "Use the magnitude formula from the notes.",
                  "citations": ["vector_notes"]
                }
                """
            )
        ),
        retriever=StubRetriever(),
        retrieval_top_k=2,
        debug=True,
    )

    explanation = asyncio.run(
        explainer.explain(user_message="normalize vector [3, 4]", result=build_result())
    )

    assert explanation == "Use the magnitude formula from the notes."
    assert explainer.explanation_metadata()["citations"] == ["vector_notes"]
    assert explainer.explanation_metadata()["retrieved_documents"] == [
        {
            "doc_id": "vector_notes",
            "title": "Vector Notes",
            "source": "docs/retrieval/vector_notes.md",
        }
    ]
