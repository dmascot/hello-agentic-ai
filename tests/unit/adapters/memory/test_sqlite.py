import asyncio

from adapters.memory.sqlite import SQLiteMemoryStore


def test_sqlite_memory_store_persists_preferences_and_examples(tmp_path) -> None:
    store = SQLiteMemoryStore(database_path=str(tmp_path / "memory.sqlite3"))

    asyncio.run(
        store.save_preference(namespace="alice", key="angle_mode", value="radians")
    )
    asyncio.run(
        store.save_example(
            namespace="alice",
            question="sin(90 radians)",
            final_answer="0.893997",
            tool_name="math.trig",
            tool_input={"function": "sin", "value": 90.0, "mode": "radians"},
            value=0.8939966636005579,
        )
    )

    preferences = asyncio.run(store.load_preferences(namespace="alice"))
    records = asyncio.run(
        store.search_records(namespace="alice", query="sin(90)", limit=3)
    )

    assert preferences == {"angle_mode": "radians"}
    assert len(records) == 1
    assert records[0].kind == "example"
    assert records[0].summary == "sin(90 radians) -> 0.893997"
