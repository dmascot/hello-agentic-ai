from adapters.retrieval.local import LocalDocumentRetriever
from infra.retriever_factory import build_retriever
from infra.settings import Settings


def test_build_retriever_returns_none_when_disabled() -> None:
    retriever = build_retriever(Settings())

    assert retriever is None


def test_build_retriever_returns_local_retriever(tmp_path) -> None:
    retriever = build_retriever(
        Settings(retrieval_backend="local", retrieval_corpus_path=str(tmp_path))
    )

    assert isinstance(retriever, LocalDocumentRetriever)
