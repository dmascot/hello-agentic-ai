from urllib import request

import pytest

from adapters.llm._http import HTTPJsonClient


def test_post_json_wraps_timeouts_as_runtime_error(monkeypatch) -> None:
    client = HTTPJsonClient()

    def fake_urlopen(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise TimeoutError("timed out")

    monkeypatch.setattr(request, "urlopen", fake_urlopen)

    with pytest.raises(RuntimeError, match="LLM request timed out."):
        client._post_json(
            url="http://example.com",
            payload={"hello": "world"},
            headers={"content-type": "application/json"},
            timeout_seconds=1.0,
        )
