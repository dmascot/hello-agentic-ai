from adapters.llm.router import StaticLLMRouter


class StubClient:
    async def complete_json(self, *, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError


def test_static_llm_router_returns_default_client_for_planning() -> None:
    client = StubClient()
    router = StaticLLMRouter(default_client=client)

    assert router.client_for(task="planning") is client
