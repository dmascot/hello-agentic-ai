import asyncio

from adapters.tools.vector import VectorTool


def test_vector_tool_adds_vectors() -> None:
    result = asyncio.run(
        VectorTool().run(
            {"operation": "add", "vectors": [[1, 2], [3, 4]]}
        )
    )

    assert result.ok is True
    assert result.data == {
        "operation": "add",
        "value": [4.0, 6.0],
        "value_kind": "vector",
    }


def test_vector_tool_adds_multiple_vectors() -> None:
    result = asyncio.run(
        VectorTool().run(
            {"operation": "add", "vectors": [[1, 2], [3, 4], [5, 6]]}
        )
    )

    assert result.ok is True
    assert result.data == {
        "operation": "add",
        "value": [9.0, 12.0],
        "value_kind": "vector",
    }


def test_vector_tool_normalizes_vector() -> None:
    result = asyncio.run(
        VectorTool().run(
            {"operation": "normalize", "vectors": [[3, 4]]}
        )
    )

    assert result.ok is True
    assert result.data == {
        "operation": "normalize",
        "value": [0.6, 0.8],
        "value_kind": "vector",
    }


def test_vector_tool_computes_magnitude() -> None:
    result = asyncio.run(
        VectorTool().run(
            {"operation": "magnitude", "vectors": [[3, 4]]}
        )
    )

    assert result.ok is True
    assert result.data == {
        "operation": "magnitude",
        "value": 5.0,
        "value_kind": "scalar",
    }


def test_vector_tool_rejects_zero_vector_normalization() -> None:
    result = asyncio.run(
        VectorTool().run(
            {"operation": "normalize", "vectors": [[0, 0]]}
        )
    )

    assert result.ok is False
    assert result.error == "Cannot normalize the zero vector."


def test_vector_tool_rejects_shape_mismatch() -> None:
    result = asyncio.run(
        VectorTool().run(
            {"operation": "dot", "vectors": [[1, 2], [3, 4, 5]]}
        )
    )

    assert result.ok is False
    assert result.data["category"] == "validation_error"
    assert result.error == "Vector dimensions must match."
