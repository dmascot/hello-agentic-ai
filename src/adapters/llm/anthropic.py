from adapters.llm._http import HTTPJsonClient


class AnthropicClient(HTTPJsonClient):
    def __init__(
        self,
        *,
        model: str,
        api_key: str,
        base_url: str = "https://api.anthropic.com/v1/messages",
        timeout_seconds: float = 15.0,
    ) -> None:
        self._model = model
        self._api_key = api_key
        self._base_url = base_url
        self._timeout_seconds = timeout_seconds

    async def complete_json(self, *, system_prompt: str, user_prompt: str) -> str:
        response = self._post_json(
            url=self._base_url,
            payload={
                "model": self._model,
                "max_tokens": 800,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_prompt}],
            },
            headers={
                "x-api-key": self._api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            timeout_seconds=self._timeout_seconds,
        )
        return str(response["content"][0]["text"])
