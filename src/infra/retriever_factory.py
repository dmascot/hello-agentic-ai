from adapters.retrieval.local import LocalDocumentRetriever
from application.ports.retriever import Retriever
from infra.settings import Settings


def build_retriever(settings: Settings) -> Retriever | None:
    if settings.retrieval_backend == "none":
        return None
    if settings.retrieval_backend == "local":
        return LocalDocumentRetriever(corpus_path=settings.retrieval_corpus_path)
    return None
