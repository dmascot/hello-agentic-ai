import asyncio
from dataclasses import dataclass

from adapters.reflectors.math_result import MathResultReflector
from adapters.tools.arithmetic import ArithmeticTool
from adapters.tools.equation import EquationTool
from adapters.tools.executor import LocalToolExecutor
from adapters.tools.expression import ExpressionTool
from adapters.tools.mcp_proxy import MCPToolProxy
from adapters.tools.registry import ToolRegistry
from adapters.tools.trig import TrigTool
from adapters.tools.vector import VectorTool
from application.policies.retry import RetryPolicy
from application.runtime import AgentRuntime
from infra.explainer_factory import build_explainer
from infra.mcp_factory import build_mcp_client
from infra.memory_factory import build_memory_store
from infra.planner_factory import build_planner
from infra.settings import Settings
from infra.telemetry_factory import build_telemetry


@dataclass(frozen=True)
class RuntimeComponents:
    runtime: AgentRuntime
    explainer: object | None
    memory_store: object | None
    telemetry: object | None


async def build_runtime_components_async(
    settings: Settings,
    *,
    explain: bool,
) -> RuntimeComponents:
    mcp_client = build_mcp_client(settings)
    mcp_tools = []
    if mcp_client is not None:
        capabilities = await mcp_client.list_capabilities()
        mcp_tools = [
            MCPToolProxy(client=mcp_client, capability=capability)
            for capability in capabilities
        ]
    tool_registry = ToolRegistry(
        [ArithmeticTool(), EquationTool(), ExpressionTool(), TrigTool(), VectorTool(), *mcp_tools]
    )
    tool_executor = LocalToolExecutor(
        tool_registry,
        timeout_seconds=settings.tool_timeout_seconds,
    )
    planner = build_planner(
        settings,
        tuple(tool.name for tool in mcp_tools),
        {tool.name: tool.contract for tool in mcp_tools},
    )
    explainer = build_explainer(settings) if explain else None
    memory_store = build_memory_store(settings)
    telemetry = build_telemetry(settings)
    runtime = AgentRuntime(
        planner=planner,
        reflector=MathResultReflector(),
        tools=tool_executor,
        retry_policy=RetryPolicy(max_retries=settings.max_retries),
        state_capacity=settings.session_memory_size,
        memory_store=memory_store,
        memory_retrieval_limit=settings.memory_retrieval_limit,
        telemetry=telemetry,
    )
    return RuntimeComponents(
        runtime=runtime,
        explainer=explainer,
        memory_store=memory_store,
        telemetry=telemetry,
    )


def build_runtime_components(settings: Settings, *, explain: bool) -> RuntimeComponents:
    return asyncio.run(build_runtime_components_async(settings, explain=explain))
