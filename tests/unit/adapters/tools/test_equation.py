import asyncio

from adapters.tools.equation import EquationTool


def test_equation_tool_solves_single_variable_equation() -> None:
    result = asyncio.run(EquationTool().run({"query": "solve x + 2 = 5"}))

    assert result.ok is True
    assert result.data == {
        "equations": ["x + 2 = 5"],
        "value": {"x": 3.0},
        "value_kind": "bindings",
    }


def test_equation_tool_solves_two_by_two_linear_system() -> None:
    result = asyncio.run(EquationTool().run({"query": "a + b = 2 and a - b = 3"}))

    assert result.ok is True
    assert result.data == {
        "equations": ["a + b = 2", "a - b = 3"],
        "value": {"a": 2.5, "b": -0.5},
        "value_kind": "bindings",
    }


def test_equation_tool_accepts_implicit_multiplication() -> None:
    result = asyncio.run(EquationTool().run({"query": "solve 2x - 3 = 7"}))

    assert result.ok is True
    assert result.data["value"] == {"x": 5.0}


def test_equation_tool_rejects_inconsistent_equation() -> None:
    result = asyncio.run(EquationTool().run({"query": "solve 0x + 1 = 0"}))

    assert result.ok is False
    assert result.error == "Equation is inconsistent and has no solution."


def test_equation_tool_rejects_non_unique_system() -> None:
    result = asyncio.run(EquationTool().run({"query": "x + y = 2 and 2x + 2y = 4"}))

    assert result.ok is False
    assert result.error == "System does not have a unique solution."
