import asyncio

from adapters.planners.arithmetic import ArithmeticPlanner
from adapters.reflectors.arithmetic_result import ArithmeticResultReflector
from adapters.tools.arithmetic import ArithmeticTool
from adapters.tools.executor import LocalToolExecutor
from adapters.tools.registry import ToolRegistry
from application.runtime import AgentRuntime
from domain.goal import Goal
from infra.cli import parse_args
from infra.logging import configure_logging
from infra.settings import Settings


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    args = parse_args()

    runtime = AgentRuntime(
        planner=ArithmeticPlanner(),
        reflector=ArithmeticResultReflector(),
        tools=LocalToolExecutor(ToolRegistry([ArithmeticTool()])),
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
