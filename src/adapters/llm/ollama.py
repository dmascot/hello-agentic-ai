from adapters.llm._http import HTTPJsonClient


class OllamaClient(HTTPJsonClient):
    def __init__(
        self,
        *,
        model: str,
        base_url: str = "http://127.0.0.1:11434/api/chat",
        timeout_seconds: float = 15.0,
    ) -> None:
        self._model = model
        self._base_url = base_url
        self._timeout_seconds = timeout_seconds

    async def complete_json(self, *, system_prompt: str, user_prompt: str) -> str:
        response = self._post_json(
            url=self._base_url,
            payload={
                "model": self._model,
                "format": "json",
                "stream": False,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            headers={"Content-Type": "application/json"},
            timeout_seconds=self._timeout_seconds,
        )
        return str(response["message"]["content"])
