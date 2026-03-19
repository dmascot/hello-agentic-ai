import re
from pathlib import Path

from application.ports.retriever import Retriever
from domain.document import Document


class LocalDocumentRetriever(Retriever):
    def __init__(self, *, corpus_path: str) -> None:
        self._corpus_path = Path(corpus_path)

    async def retrieve(self, *, query: str, top_k: int) -> list[Document]:
        if top_k <= 0 or not self._corpus_path.exists():
            return []
        query_terms = self._terms(query)
        if not query_terms:
            return []

        matches: list[tuple[int, Document]] = []
        for path in sorted(self._corpus_path.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in {".md", ".txt"}:
                continue
            content = path.read_text(encoding="utf-8").strip()
            if not content:
                continue
            title = self._title_for(path, content)
            searchable = self._terms(f"{title}\n{content}")
            score = len(query_terms & searchable)
            if score == 0:
                continue
            matches.append(
                (
                    score,
                    Document(
                        doc_id=path.stem,
                        title=title,
                        content=content,
                        source=str(path),
                    ),
                )
            )
        matches.sort(key=lambda item: (-item[0], item[1].doc_id))
        return [document for _, document in matches[:top_k]]

    def _terms(self, value: str) -> set[str]:
        return set(re.findall(r"[a-z0-9]+", value.lower()))

    def _title_for(self, path: Path, content: str) -> str:
        first_line = content.splitlines()[0].strip() if content.splitlines() else ""
        if first_line.startswith("#"):
            return first_line.lstrip("#").strip() or path.stem
        return path.stem
