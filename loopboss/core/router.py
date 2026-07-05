"""Conditional edge logic deciding whether to refine, break down, or end."""
import os

from core.state import GraphState

CONVERGENCE_THRESHOLD = float(os.environ.get("CONVERGENCE_THRESHOLD", 7.5))
MIN_IMPROVEMENT = 0.3


def route_after_critic(state: GraphState) -> str:
    critique = state["critique"]
    overall = critique.get("overall", 0.0)
    history = state["score_history"]

    if overall >= CONVERGENCE_THRESHOLD:
        state["status"] = "converged"
        return "breakdown"

    if state["iteration"] >= state["max_iterations"]:
        state["status"] = "max_iter"
        return "breakdown"

    if len(history) >= 3:
        last_two_deltas = [history[i] - history[i - 1] for i in range(-1, -3, -1)]
        if all(d < MIN_IMPROVEMENT for d in last_two_deltas):
            state["status"] = "max_iter"
            return "breakdown"

    return "refiner"
