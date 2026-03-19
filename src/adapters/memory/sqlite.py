import json
import re
import sqlite3
from pathlib import Path

from application.ports.memory_store import MemoryStore
from domain.memory import MemoryRecord


class SQLiteMemoryStore(MemoryStore):
    def __init__(self, *, database_path: str) -> None:
        self._database_path = Path(database_path)
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    async def load_preferences(self, *, namespace: str) -> dict[str, str]:
        with sqlite3.connect(self._database_path) as connection:
            rows = connection.execute(
                "SELECT key, value FROM preferences WHERE namespace = ?",
                (namespace,),
            ).fetchall()
        return {str(key): str(value) for key, value in rows}

    async def search_records(
        self,
        *,
        namespace: str,
        query: str,
        limit: int,
    ) -> list[MemoryRecord]:
        normalized = self._normalize_text(query)
        if not normalized:
            return []
        with sqlite3.connect(self._database_path) as connection:
            rows = connection.execute(
                """
                SELECT question, final_answer, tool_name, tool_input_json, value_json
                FROM examples
                WHERE namespace = ?
                ORDER BY id DESC
                LIMIT 50
                """,
                (namespace,),
            ).fetchall()
        matches = [
            row
            for row in rows
            if normalized in self._normalize_text(str(row[0]))
            or normalized in self._normalize_text(str(row[1]))
        ]
        return [
            MemoryRecord(
                kind="example",
                namespace=namespace,
                key=str(question),
                value=str(final_answer),
                summary=f"{question} -> {final_answer}",
                metadata={
                    "tool_name": tool_name,
                    "tool_input": json.loads(tool_input_json),
                    "value": json.loads(value_json),
                },
            )
            for question, final_answer, tool_name, tool_input_json, value_json in matches[:limit]
        ]

    async def save_preference(
        self,
        *,
        namespace: str,
        key: str,
        value: str,
    ) -> None:
        with sqlite3.connect(self._database_path) as connection:
            connection.execute(
                """
                INSERT INTO preferences (namespace, key, value)
                VALUES (?, ?, ?)
                ON CONFLICT(namespace, key) DO UPDATE SET value = excluded.value
                """,
                (namespace, key, value),
            )
            connection.commit()

    def _normalize_text(self, value: str) -> str:
        return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", value.lower())).strip()

    async def save_example(
        self,
        *,
        namespace: str,
        question: str,
        final_answer: str,
        tool_name: str,
        tool_input: dict,
        value: object,
    ) -> None:
        with sqlite3.connect(self._database_path) as connection:
            connection.execute(
                """
                INSERT INTO examples (
                    namespace,
                    question,
                    final_answer,
                    tool_name,
                    tool_input_json,
                    value_json
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    namespace,
                    question,
                    final_answer,
                    tool_name,
                    json.dumps(tool_input, sort_keys=True),
                    json.dumps(value),
                ),
            )
            connection.commit()

    def _initialize(self) -> None:
        with sqlite3.connect(self._database_path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS preferences (
                    namespace TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    PRIMARY KEY (namespace, key)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS examples (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    namespace TEXT NOT NULL,
                    question TEXT NOT NULL,
                    final_answer TEXT NOT NULL,
                    tool_name TEXT NOT NULL,
                    tool_input_json TEXT NOT NULL,
                    value_json TEXT NOT NULL
                )
                """
            )
            connection.commit()
