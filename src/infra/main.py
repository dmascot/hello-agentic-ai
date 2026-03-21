import asyncio
import json
import sys

from adapters.reflectors.math_result import MathResultReflector
from adapters.tools.arithmetic import ArithmeticTool
from adapters.tools.executor import LocalToolExecutor
from adapters.tools.expression import ExpressionTool
from adapters.tools.mcp_proxy import MCPToolProxy
from adapters.tools.registry import ToolRegistry
from adapters.tools.trig import TrigTool
from adapters.tools.vector import VectorTool
from application.policies.retry import RetryPolicy
from application.runtime import AgentRuntime
from domain.agent_state import AgentState
from domain.goal import Goal
from infra.cli import parse_args
from infra.explainer_factory import build_explainer
from infra.logging import configure_logging
from infra.mcp_factory import build_mcp_client
from infra.memory_factory import build_memory_store
from infra.planner_factory import build_planner
from infra.settings import Settings


def _format_llm_debug_value(value: object) -> str:
    try:
        if isinstance(value, str):
            return json.dumps(json.loads(value), indent=2)
        return json.dumps(value, indent=2)
    except (TypeError, ValueError, json.JSONDecodeError):
        return str(value)


def _print_llm_metadata(settings: Settings, result) -> None:
    if settings.llm_provider == "none":
        return
    planner_events = [
        observation
        for observation in result.observations
        if observation.event == "planner_decision"
    ]
    if planner_events:
        latest = planner_events[-1].data
        planner_name = str(latest.get("planner", "unknown"))
        fallback = bool(latest.get("fallback", False))
        message = f"[planner={planner_name} fallback={'yes' if fallback else 'no'}]"
        reason = latest.get("fallback_reason")
        if reason:
            message = f"{message} reason={reason}"
        print(message, file=sys.stderr)
        if settings.llm_debug:
            validated_plan = latest.get("validated_plan")
            if validated_plan:
                print(
                    f"[llm-debug] validated_plan={_format_llm_debug_value(validated_plan)}",
                    file=sys.stderr,
                )
            raw_response = latest.get("raw_response")
            if raw_response:
                print(
                    f"[llm-debug] raw_response={_format_llm_debug_value(raw_response)}",
                    file=sys.stderr,
                )
        if settings.llm_debug and fallback:
            error = latest.get("fallback_error")
            if error:
                print(f"[llm-debug] error={error}", file=sys.stderr)


def _print_explainer_metadata(settings: Settings, explainer) -> None:
    if explainer is None:
        return
    metadata = explainer.explanation_metadata()
    fallback = bool(metadata.get("fallback", False))
    message = f"[explainer=llm fallback={'yes' if fallback else 'no'}]"
    reason = metadata.get("fallback_reason")
    if reason:
        message = f"{message} reason={reason}"
    print(message, file=sys.stderr)
    if settings.llm_debug:
        raw_response = metadata.get("raw_response")
        if raw_response:
            print(
                f"[llm-debug] explain_raw_response={_format_llm_debug_value(raw_response)}",
                file=sys.stderr,
            )
        retrieved_documents = metadata.get("retrieved_documents")
        if retrieved_documents:
            print(
                f"[llm-debug] retrieved_documents={_format_llm_debug_value(retrieved_documents)}",
                file=sys.stderr,
            )


def _run_turn(
    *,
    runtime: AgentRuntime,
    explainer,
    memory_store,
    settings: Settings,
    user_message: str,
    state: AgentState | None = None,
):
    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="Solve the user's arithmetic question.",
                success_criteria="Return the correct numeric result or a validation error.",
            ),
            user_message=user_message,
            state=state,
            memory_namespace=settings.memory_namespace if memory_store is not None else None,
        )
    )
    _print_llm_metadata(settings, result)
    explanation = (
        asyncio.run(explainer.explain(user_message=user_message, result=result))
        if explainer
        else None
    )
    _print_explainer_metadata(settings, explainer)
    print(result.final_message)
    if explanation:
        print()
        print(explanation)
        citations = explainer.explanation_metadata().get("citations") if explainer else None
        if citations:
            print()
            print("Sources: " + ", ".join(str(citation) for citation in citations))
    return result


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    args = parse_args()
    mcp_client = build_mcp_client(settings)
    mcp_tools = []
    if mcp_client is not None:
        capabilities = asyncio.run(mcp_client.list_capabilities())
        mcp_tools = [
            MCPToolProxy(client=mcp_client, capability=capability)
            for capability in capabilities
        ]
    tool_registry = ToolRegistry(
        [ArithmeticTool(), ExpressionTool(), TrigTool(), VectorTool(), *mcp_tools]
    )
    tool_executor = LocalToolExecutor(tool_registry)
    planner = build_planner(
        settings,
        tuple(tool.name for tool in mcp_tools),
        {tool.name: tool.contract for tool in mcp_tools},
    )
    explainer = build_explainer(settings) if args.explain else None
    memory_store = build_memory_store(settings)

    runtime = AgentRuntime(
        planner=planner,
        reflector=MathResultReflector(),
        tools=tool_executor,
        retry_policy=RetryPolicy(max_retries=settings.max_retries),
        state_capacity=settings.session_memory_size,
        memory_store=memory_store,
        memory_retrieval_limit=settings.memory_retrieval_limit,
    )
    if args.session:
        state: AgentState | None = None
        current_message = args.user_message.strip()
        while True:
            if current_message:
                result = _run_turn(
                    runtime=runtime,
                    explainer=explainer,
                    memory_store=memory_store,
                    settings=settings,
                    user_message=current_message,
                    state=state,
                )
                state = result.state
                print()
            try:
                current_message = input("math> ").strip()
            except EOFError:
                break
            if current_message.lower() in {"exit", "quit"}:
                break
        return

    _run_turn(
        runtime=runtime,
        explainer=explainer,
        memory_store=memory_store,
        settings=settings,
        user_message=args.user_message,
    )


if __name__ == "__main__":
    main()
