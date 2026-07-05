"""Refiner node — improve prioritization using critique reasoning when score below threshold."""
import logging

from core.llm_client import call_llm, parse_json_response
from core.state import GraphState

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are refining a task prioritization based on specific critic feedback.
Address the critique reasoning directly — do not just restate the previous answer.

Respond ONLY with valid JSON:
{"task": "...", "urgency": 0-10, "importance": 0-10, "reason": "one sentence addressing the critique"}"""


def refiner_node(state: GraphState) -> GraphState:
    critique = state["critique"]
    winning = state["winning_task"]

    prompt = (
        f"Previous winning task: {winning.get('task')}\n"
        f"Previous urgency/importance: {winning.get('urgency')}/{winning.get('importance')}\n"
        f"Critique reasoning: {critique.get('reasoning')}\n"
        f"Critique scores — clarity: {critique.get('clarity')}, realism: {critique.get('realism')}, "
        f"priority_logic: {critique.get('priority_logic')}\n\n"
        "Refine this prioritization to directly address the critique reasoning above."
    )

    text, tokens = call_llm(SYSTEM_PROMPT, prompt, temperature=0.5)
    parsed = parse_json_response(text)

    if parsed:
        state["winning_task"] = parsed
        if state["prioritized_tasks"]:
            state["prioritized_tasks"][0] = parsed
    else:
        logger.error("Refiner received unparseable response: %s", text)

    state["iteration"] = state.get("iteration", 0) + 1
    state["tokens_used"] = state.get("tokens_used", 0) + tokens
    return state
