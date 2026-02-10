"""
Enhanced Multi-Agent Orchestrator
=================================
State-machine-based orchestrator with:
  - Agent lifecycle management and state transitions
  - Parallel agent execution where independent
  - Execution traces with timing and cost tracking
  - Feedback loops for self-correction
  - Retry logic with exponential backoff
  - Agent dependency graph resolution

This replaces the simple linear pipeline with a sophisticated
directed acyclic graph (DAG) execution engine.
"""

import asyncio
import logging
import time
import traceback
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional, Callable, Awaitable

logger = logging.getLogger("orchestrator")


# ---------------------------------------------------------------------------
# Enums & Data Structures
# ---------------------------------------------------------------------------

class AgentState(str, Enum):
    """Lifecycle state of an individual agent execution."""
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    RETRYING = "retrying"


class PipelineState(str, Enum):
    """Overall pipeline execution state."""
    IDLE = "idle"
    PLANNING = "planning"
    EXECUTING = "executing"
    AGGREGATING = "aggregating"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class AgentResult:
    """Result from a single agent execution."""
    agent_name: str
    state: AgentState
    data: Any = None
    error: Optional[str] = None
    start_time: float = 0.0
    end_time: float = 0.0
    duration_ms: float = 0.0
    retries: int = 0
    tokens_used: int = 0
    cost_usd: float = 0.0

    @property
    def success(self) -> bool:
        return self.state == AgentState.COMPLETED


@dataclass
class ExecutionTrace:
    """Complete trace of a pipeline execution."""
    trace_id: str
    query: str
    pipeline_state: PipelineState = PipelineState.IDLE
    intent: Optional[str] = None
    agent_results: list[AgentResult] = field(default_factory=list)
    total_duration_ms: float = 0.0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    start_time: float = 0.0
    end_time: float = 0.0
    final_response: Optional[str] = None
    metadata: dict = field(default_factory=dict)

    def add_result(self, result: AgentResult):
        self.agent_results.append(result)
        self.total_tokens += result.tokens_used
        self.total_cost_usd += result.cost_usd

    def to_dict(self) -> dict:
        return {
            "trace_id": self.trace_id,
            "query": self.query,
            "pipeline_state": self.pipeline_state.value,
            "intent": self.intent,
            "agents": [
                {
                    "name": r.agent_name,
                    "state": r.state.value,
                    "duration_ms": round(r.duration_ms, 2),
                    "retries": r.retries,
                    "tokens": r.tokens_used,
                    "cost_usd": round(r.cost_usd, 6),
                    "error": r.error,
                }
                for r in self.agent_results
            ],
            "total_duration_ms": round(self.total_duration_ms, 2),
            "total_tokens": self.total_tokens,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "metadata": self.metadata,
        }


@dataclass
class AgentTask:
    """Defines an agent task within the execution DAG."""
    name: str
    execute_fn: Callable[..., Awaitable[Any]]
    dependencies: list[str] = field(default_factory=list)
    max_retries: int = 2
    timeout_seconds: float = 30.0
    required: bool = True  # If False, failure won't halt pipeline
    args: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

class MultiAgentOrchestrator:
    """
    DAG-based multi-agent orchestrator.
    
    Executes agents in dependency order, running independent agents
    in parallel. Supports retries, timeouts, and feedback loops.
    
    Usage:
        orchestrator = MultiAgentOrchestrator()
        orchestrator.add_task(AgentTask("coordinator", coord_fn))
        orchestrator.add_task(AgentTask("retrieval", ret_fn, dependencies=["coordinator"]))
        orchestrator.add_task(AgentTask("analytics", analytics_fn, dependencies=["retrieval"]))
        orchestrator.add_task(AgentTask("summary", summary_fn, dependencies=["analytics"]))
        trace = await orchestrator.execute("What are total sales?")
    """

    def __init__(self, max_parallel: int = 4):
        self.tasks: dict[str, AgentTask] = {}
        self.max_parallel = max_parallel
        self._semaphore = asyncio.Semaphore(max_parallel)

    def add_task(self, task: AgentTask):
        """Register an agent task in the execution DAG."""
        self.tasks[task.name] = task

    def clear_tasks(self):
        """Remove all registered tasks."""
        self.tasks.clear()

    def _resolve_execution_order(self) -> list[list[str]]:
        """
        Topological sort with level grouping.
        Returns list of levels, where each level is a list of task names
        that can be executed in parallel.
        """
        in_degree: dict[str, int] = {name: 0 for name in self.tasks}
        adj: dict[str, list[str]] = {name: [] for name in self.tasks}

        for name, task in self.tasks.items():
            for dep in task.dependencies:
                if dep in self.tasks:
                    adj[dep].append(name)
                    in_degree[name] += 1

        # BFS-based level grouping
        queue = [name for name, deg in in_degree.items() if deg == 0]
        levels: list[list[str]] = []

        while queue:
            levels.append(queue[:])
            next_queue = []
            for name in queue:
                for neighbor in adj[name]:
                    in_degree[neighbor] -= 1
                    if in_degree[neighbor] == 0:
                        next_queue.append(neighbor)
            queue = next_queue

        return levels

    async def _execute_single_task(
        self,
        task: AgentTask,
        context: dict[str, Any],
    ) -> AgentResult:
        """Execute a single agent task with retries and timeout."""
        result = AgentResult(agent_name=task.name, state=AgentState.RUNNING)
        result.start_time = time.time()

        for attempt in range(task.max_retries + 1):
            try:
                async with self._semaphore:
                    result.state = AgentState.RUNNING
                    logger.info(
                        f"  [{task.name}] executing (attempt {attempt + 1}/{task.max_retries + 1})"
                    )

                    # Build kwargs from context (dependency outputs)
                    kwargs = {**task.args}
                    for dep in task.dependencies:
                        if dep in context:
                            kwargs[f"{dep}_result"] = context[dep]

                    # Execute with timeout
                    output = await asyncio.wait_for(
                        task.execute_fn(**kwargs),
                        timeout=task.timeout_seconds,
                    )

                    result.state = AgentState.COMPLETED
                    result.data = output

                    # Extract token/cost info if present
                    if isinstance(output, dict):
                        result.tokens_used = output.get("tokens_used", 0)
                        result.cost_usd = output.get("cost_usd", 0.0)

                    break  # Success, exit retry loop

            except asyncio.TimeoutError:
                result.error = f"Timeout after {task.timeout_seconds}s"
                result.retries = attempt
                logger.warning(f"  [{task.name}] timeout on attempt {attempt + 1}")

            except Exception as e:
                result.error = str(e)
                result.retries = attempt
                logger.warning(
                    f"  [{task.name}] error on attempt {attempt + 1}: {e}"
                )
                if attempt < task.max_retries:
                    result.state = AgentState.RETRYING
                    await asyncio.sleep(0.5 * (2 ** attempt))  # Exponential backoff

        if result.state != AgentState.COMPLETED:
            result.state = AgentState.FAILED

        result.end_time = time.time()
        result.duration_ms = (result.end_time - result.start_time) * 1000
        return result

    async def execute(
        self,
        query: str,
        trace_id: str = "",
        initial_context: Optional[dict] = None,
    ) -> ExecutionTrace:
        """
        Execute the full agent pipeline for a given query.
        
        Returns an ExecutionTrace with all results, timings, and metadata.
        """
        trace = ExecutionTrace(
            trace_id=trace_id or f"trace-{int(time.time() * 1000)}",
            query=query,
            pipeline_state=PipelineState.PLANNING,
            start_time=time.time(),
        )

        context: dict[str, Any] = initial_context or {}
        context["query"] = query

        try:
            # Resolve execution order
            levels = self._resolve_execution_order()
            logger.info(
                f"Execution plan: {[[t for t in level] for level in levels]}"
            )
            trace.pipeline_state = PipelineState.EXECUTING

            for level_idx, level in enumerate(levels):
                logger.info(
                    f"Level {level_idx + 1}/{len(levels)}: "
                    f"executing {level} in parallel"
                )

                # Execute all tasks at this level in parallel
                tasks_to_run = [
                    self._execute_single_task(self.tasks[name], context)
                    for name in level
                    if name in self.tasks
                ]

                results = await asyncio.gather(*tasks_to_run, return_exceptions=True)

                # Process results
                for i, r in enumerate(results):
                    task_name = level[i]

                    if isinstance(r, Exception):
                        agent_result = AgentResult(
                            agent_name=task_name,
                            state=AgentState.FAILED,
                            error=str(r),
                            start_time=time.time(),
                            end_time=time.time(),
                        )
                    else:
                        agent_result = r

                    trace.add_result(agent_result)

                    # Store output in context for dependents
                    if agent_result.success:
                        context[task_name] = agent_result.data
                    elif self.tasks[task_name].required:
                        logger.error(
                            f"Required agent [{task_name}] failed: {agent_result.error}"
                        )
                        # Don't halt; continue with None context
                        context[task_name] = None

            trace.pipeline_state = PipelineState.AGGREGATING

            # Final response assembly
            trace.final_response = context.get("summary") or context.get("report")
            trace.pipeline_state = PipelineState.COMPLETED

        except Exception as e:
            trace.pipeline_state = PipelineState.FAILED
            trace.metadata["error"] = str(e)
            trace.metadata["traceback"] = traceback.format_exc()
            logger.error(f"Pipeline failed: {e}")

        trace.end_time = time.time()
        trace.total_duration_ms = (trace.end_time - trace.start_time) * 1000

        logger.info(
            f"Pipeline completed in {trace.total_duration_ms:.1f}ms "
            f"({len(trace.agent_results)} agents, "
            f"{trace.total_tokens} tokens, "
            f"${trace.total_cost_usd:.4f})"
        )

        return trace


# ---------------------------------------------------------------------------
# Pipeline Builder — constructs orchestration DAGs for different intents
# ---------------------------------------------------------------------------

class PipelineBuilder:
    """
    Factory that builds orchestration pipelines for different query intents.
    
    Intent-to-pipeline mapping:
      chat_qa    -> [coordinator, retrieval, summary]
      analytics  -> [coordinator, retrieval, analytics, summary]
      anomaly    -> [coordinator, retrieval, anomaly, summary]
      summary    -> [coordinator, retrieval, analytics, anomaly, summary]
      report     -> [coordinator, retrieval, analytics, anomaly, report]
      data_query -> [coordinator, retrieval, summary]
    """

    @staticmethod
    def build_for_intent(
        intent: str,
        coordinator_fn,
        retrieval_fn,
        analytics_fn,
        anomaly_fn,
        summary_fn,
        report_fn,
        query_params: dict = None,
    ) -> MultiAgentOrchestrator:
        """Build an orchestrator configured for the given intent."""
        orchestrator = MultiAgentOrchestrator()

        # All pipelines start with coordinator
        orchestrator.add_task(AgentTask(
            name="coordinator",
            execute_fn=coordinator_fn,
            dependencies=[],
            max_retries=1,
            timeout_seconds=15.0,
            args=query_params or {},
        ))

        # Retrieval depends on coordinator
        orchestrator.add_task(AgentTask(
            name="retrieval",
            execute_fn=retrieval_fn,
            dependencies=["coordinator"],
            max_retries=1,
            timeout_seconds=10.0,
        ))

        if intent in ("analytics", "summary", "report"):
            orchestrator.add_task(AgentTask(
                name="analytics",
                execute_fn=analytics_fn,
                dependencies=["retrieval"],
                max_retries=1,
                timeout_seconds=10.0,
            ))

        if intent in ("anomaly", "summary", "report"):
            # Anomaly can run in parallel with analytics
            orchestrator.add_task(AgentTask(
                name="anomaly",
                execute_fn=anomaly_fn,
                dependencies=["retrieval"],
                max_retries=1,
                timeout_seconds=10.0,
                required=False,  # Non-blocking for chat
            ))

        # Summary or Report as the final stage
        if intent == "report":
            deps = ["retrieval"]
            if "analytics" in orchestrator.tasks:
                deps.append("analytics")
            if "anomaly" in orchestrator.tasks:
                deps.append("anomaly")
            orchestrator.add_task(AgentTask(
                name="report",
                execute_fn=report_fn,
                dependencies=deps,
                max_retries=2,
                timeout_seconds=60.0,
            ))
        else:
            deps = ["retrieval"]
            if "analytics" in orchestrator.tasks:
                deps.append("analytics")
            if "anomaly" in orchestrator.tasks:
                deps.append("anomaly")
            orchestrator.add_task(AgentTask(
                name="summary",
                execute_fn=summary_fn,
                dependencies=deps,
                max_retries=2,
                timeout_seconds=45.0,
            ))

        return orchestrator

    @staticmethod
    def get_agent_dependency_graph(intent: str) -> dict:
        """Return the dependency graph for visualization."""
        base = {
            "coordinator": [],
            "retrieval": ["coordinator"],
        }

        if intent in ("analytics", "summary", "report"):
            base["analytics"] = ["retrieval"]
        if intent in ("anomaly", "summary", "report"):
            base["anomaly"] = ["retrieval"]

        if intent == "report":
            deps = ["retrieval"]
            if "analytics" in base:
                deps.append("analytics")
            if "anomaly" in base:
                deps.append("anomaly")
            base["report"] = deps
        else:
            deps = ["retrieval"]
            if "analytics" in base:
                deps.append("analytics")
            if "anomaly" in base:
                deps.append("anomaly")
            base["summary"] = deps

        return base
