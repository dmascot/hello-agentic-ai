import asyncio

from adapters.tools.vector import VectorTool


def test_vector_tool_adds_vectors() -> None:
    result = asyncio.run(
        VectorTool().run(
            {"operation": "add", "vector_a": [1, 2], "vector_b": [3, 4]}
        )
    )

    assert result.ok is True
    assert result.data == {
        "operation": "add",
        "value": [4.0, 6.0],
        "value_kind": "vector",
    }


def test_vector_tool_rejects_shape_mismatch() -> None:
    result = asyncio.run(
        VectorTool().run(
            {"operation": "dot", "vector_a": [1, 2], "vector_b": [3, 4, 5]}
        )
    )

    assert result.ok is False
    assert result.data["category"] == "validation_error"
    assert result.error == "Vector dimensions must match."
