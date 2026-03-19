import json
from typing import Any
from urllib import request
from urllib.error import HTTPError, URLError


class HTTPJsonClient:
    def _post_json(
        self,
        *,
        url: str,
        payload: dict[str, Any],
        headers: dict[str, str],
        timeout_seconds: float,
    ) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        http_request = request.Request(url=url, data=body, headers=headers, method="POST")
        try:
            with request.urlopen(http_request, timeout=timeout_seconds) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:  # pragma: no cover - network integration path
            raise RuntimeError(f"LLM request failed with status {exc.code}.") from exc
        except URLError as exc:  # pragma: no cover - network integration path
            raise RuntimeError("LLM request could not reach the provider.") from exc
        except TimeoutError as exc:  # pragma: no cover - network integration path
            raise RuntimeError("LLM request timed out.") from exc
