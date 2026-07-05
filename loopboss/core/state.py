"""GraphState — shared state threaded through the LangGraph prioritization loop."""
from typing import TypedDict


class GraphState(TypedDict):
    user_id: str
    chat_id: str
    raw_tasks: list[str]
    prioritized_tasks: list[dict]  # {task, urgency, importance, reason}
    winning_task: dict
    micro_steps: list[str]  # always exactly 3 steps
    current_step_index: int
    critique: dict  # {clarity, realism, priority_logic, overall, reasoning}
    iteration: int
    max_iterations: int  # hard cap 3, never configurable by user
    score_history: list[float]
    status: str  # "prioritizing"|"converged"|"max_iter"|"failed"
    tokens_used: int


def initial_state(user_id: str, chat_id: str, raw_tasks: list[str]) -> GraphState:
    return GraphState(
        user_id=user_id,
        chat_id=chat_id,
        raw_tasks=raw_tasks,
        prioritized_tasks=[],
        winning_task={},
        micro_steps=[],
        current_step_index=0,
        critique={},
        iteration=0,
        max_iterations=3,
        score_history=[],
        status="prioritizing",
        tokens_used=0,
    )
