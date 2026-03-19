import asyncio

from adapters.retrieval.local import LocalDocumentRetriever


def test_local_document_retriever_returns_relevant_documents(tmp_path) -> None:
    corpus = tmp_path / "retrieval"
    corpus.mkdir()
    (corpus / "trig.md").write_text(
        "# Trigonometry\nUse sine and cosine identities for angle calculations.\n",
        encoding="utf-8",
    )
    (corpus / "vector.txt").write_text(
        "Vector Notes\nMagnitude is sqrt(x^2 + y^2 + ...).\n",
        encoding="utf-8",
    )

    retriever = LocalDocumentRetriever(corpus_path=str(corpus))

    results = asyncio.run(retriever.retrieve(query="cosine angle", top_k=2))

    assert len(results) == 1
    assert results[0].doc_id == "trig"
    assert results[0].title == "Trigonometry"
