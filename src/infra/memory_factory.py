from adapters.memory.sqlite import SQLiteMemoryStore
from application.ports.memory_store import MemoryStore
from infra.settings import Settings


def build_memory_store(settings: Settings) -> MemoryStore | None:
    if settings.memory_backend == "none":
        return None
    if settings.memory_backend == "sqlite":
        return SQLiteMemoryStore(database_path=settings.memory_database_path)
    return None
