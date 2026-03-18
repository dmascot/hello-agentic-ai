import asyncio

from adapters.planners.math import MathPlanner
from adapters.reflectors.math_result import MathResultReflector
from adapters.tools.arithmetic import ArithmeticTool
from adapters.tools.executor import LocalToolExecutor
from adapters.tools.expression import ExpressionTool
from adapters.tools.registry import ToolRegistry
from adapters.tools.trig import TrigTool
from adapters.tools.vector import VectorTool
from application.policies.retry import RetryPolicy
from application.runtime import AgentRuntime
from domain.goal import Goal
from infra.cli import parse_args
from infra.logging import configure_logging
from infra.settings import Settings


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    args = parse_args()
    tool_registry = ToolRegistry([ArithmeticTool(), ExpressionTool(), TrigTool(), VectorTool()])
    tool_executor = LocalToolExecutor(tool_registry)

    runtime = AgentRuntime(
        planner=MathPlanner(),
        reflector=MathResultReflector(),
        tools=tool_executor,
        retry_policy=RetryPolicy(max_retries=settings.max_retries),
    )
    result = asyncio.run(
        runtime.run(
            goal=Goal(
                description="Solve the user's arithmetic question.",
                success_criteria="Return the correct numeric result or a validation error.",
            ),
            user_message=args.user_message,
        )
    )
    print(result.final_message)


if __name__ == "__main__":
    main()
