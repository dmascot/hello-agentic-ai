from adapters.memory.sqlite import SQLiteMemoryStore
from infra.memory_factory import build_memory_store
from infra.settings import Settings


def test_build_memory_store_returns_none_when_disabled() -> None:
    store = build_memory_store(Settings())

    assert store is None


def test_build_memory_store_returns_sqlite_store(tmp_path) -> None:
    store = build_memory_store(
        Settings(memory_backend="sqlite", memory_database_path=str(tmp_path / "memory.sqlite3"))
    )

    assert isinstance(store, SQLiteMemoryStore)
