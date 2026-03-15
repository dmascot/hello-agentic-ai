from dataclasses import FrozenInstanceError

import pytest

from domain.tool import ToolContract, ToolResult


def test_tool_contract_is_frozen() -> None:
    contract = ToolContract(required=("expression",), properties={"expression": "str"})

    with pytest.raises(FrozenInstanceError):
        contract.allow_extra = True  # type: ignore


def test_tool_result_is_frozen() -> None:
    result = ToolResult(ok=True, data={"value": 4})

    with pytest.raises(FrozenInstanceError):
        result.ok = False
