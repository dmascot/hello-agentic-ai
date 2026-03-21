from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

RUNS_TOTAL = Counter(
    "agent_runs_total",
    "Total number of agent runs.",
    labelnames=("status",),
)
RUN_LATENCY_MS = Histogram(
    "agent_run_latency_ms",
    "Latency of completed agent runs in milliseconds.",
)
TOOL_CALLS_TOTAL = Counter(
    "tool_calls_total",
    "Total number of tool calls.",
    labelnames=("tool", "status"),
)
TOOL_CALL_LATENCY_MS = Histogram(
    "tool_call_latency_ms",
    "Latency of tool calls in milliseconds.",
    labelnames=("tool",),
)
PLANNER_FALLBACK_TOTAL = Counter(
    "planner_fallback_total",
    "Total number of planner fallbacks.",
)
MEMORY_HITS_TOTAL = Counter(
    "memory_hits_total",
    "Total number of memory hits loaded into state.",
)


class PrometheusTelemetry:
    def bind_run(self, *, run_id: str) -> None:
        del run_id

    def event(self, name: str, **fields: object) -> None:
        if name == "run_finished":
            RUNS_TOTAL.labels(status=str(fields.get("status", "unknown"))).inc()
            latency_ms = fields.get("latency_ms")
            if isinstance(latency_ms, int | float):
                RUN_LATENCY_MS.observe(float(latency_ms))
            return
        if name == "tool_result":
            tool = str(fields.get("tool", "unknown"))
            status = str(fields.get("status", "unknown"))
            TOOL_CALLS_TOTAL.labels(tool=tool, status=status).inc()
            latency_ms = fields.get("latency_ms")
            if isinstance(latency_ms, int | float):
                TOOL_CALL_LATENCY_MS.labels(tool=tool).observe(float(latency_ms))
            return
        if name == "planner_decision" and bool(fields.get("fallback", False)):
            PLANNER_FALLBACK_TOTAL.inc()
            return
        if name == "memory_loaded":
            count = fields.get("memory_hit_count")
            if isinstance(count, int | float):
                MEMORY_HITS_TOTAL.inc(float(count))


def render_metrics() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
