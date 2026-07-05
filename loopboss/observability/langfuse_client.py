"""Trace every loop iteration. Never logs raw task text, user messages, or conversation history."""
import os
from contextlib import contextmanager

from langfuse import Langfuse

_langfuse: Langfuse | None = None


def get_langfuse() -> Langfuse:
    global _langfuse
    if _langfuse is None:
        _langfuse = Langfuse(
            public_key=os.environ["LANGFUSE_PUBLIC_KEY"],
            secret_key=os.environ["LANGFUSE_SECRET_KEY"],
            host=os.environ.get("LANGFUSE_HOST", "https://cloud.langfuse.com"),
        )
    return _langfuse


@contextmanager
def trace_loop_run(loop_type: str, user_id: str, task_count: int, max_iterations: int):
    langfuse = get_langfuse()
    trace = langfuse.trace(
        name=f"{loop_type}_loop",
        user_id=user_id,
        metadata={"loop_type": loop_type, "task_count": task_count, "max_iterations": max_iterations},
    )
    try:
        yield trace
    finally:
        langfuse.flush()


def log_iteration_span(trace, iteration_number: int, node_name: str, score: float, tokens_used: int, latency_ms: float) -> None:
    trace.span(
        name=f"iteration_{iteration_number}_{node_name}",
        metadata={
            "iteration_number": iteration_number,
            "node_name": node_name,
            "score": score,
            "tokens_used": tokens_used,
            "latency_ms": latency_ms,
        },
    )


def log_final_span(trace, converged: bool, total_iterations: int, final_score: float, total_tokens: int) -> None:
    trace.span(
        name="final",
        metadata={
            "converged": converged,
            "total_iterations": total_iterations,
            "final_score": final_score,
            "total_tokens": total_tokens,
        },
    )
