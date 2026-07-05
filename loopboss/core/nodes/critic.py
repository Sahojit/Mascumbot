"""Critic node — score prioritization quality across clarity, realism, priority_logic."""
import logging

from core.llm_client import call_llm, parse_json_response
from core.state import GraphState

logger = logging.getLogger(__name__)

WEIGHTS = {"priority_logic": 0.5, "realism": 0.3, "clarity": 0.2}

SYSTEM_PROMPT = """You are a critic evaluating a task prioritization. Score it 0-10 on:
- clarity: is the reasoning clear and specific?
- realism: is the ranking realistic given typical constraints?
- priority_logic: does urgency/importance combination make sense?

Respond ONLY with valid JSON:
{"clarity": 0-10, "realism": 0-10, "priority_logic": 0-10, "reasoning": "one to two sentences"}"""

DEFAULT_CRITIQUE = {
    "clarity": 5.0,
    "realism": 5.0,
    "priority_logic": 5.0,
    "reasoning": "Default critique — LLM response could not be parsed.",
}


def _score(critique: dict) -> float:
    return (
        critique["priority_logic"] * WEIGHTS["priority_logic"]
        + critique["realism"] * WEIGHTS["realism"]
        + critique["clarity"] * WEIGHTS["clarity"]
    )


def critic_node(state: GraphState) -> GraphState:
    winning = state["winning_task"]
    prompt = (
        f"Winning task: {winning.get('task')}\n"
        f"Urgency: {winning.get('urgency')}, Importance: {winning.get('importance')}\n"
        f"Reason given: {winning.get('reason')}\n\nEvaluate this prioritization."
    )

    parsed = None
    tokens_total = 0
    for attempt in range(2):
        text, tokens = call_llm(SYSTEM_PROMPT, prompt, temperature=0.0)
        tokens_total += tokens
        parsed = parse_json_response(text)
        if parsed and all(k in parsed for k in ("clarity", "realism", "priority_logic")):
            break
        logger.warning("Critic JSON parse failed on attempt %d: %s", attempt + 1, text)
        parsed = None

    critique = parsed if parsed else dict(DEFAULT_CRITIQUE)
    critique["overall"] = round(_score(critique), 2)

    state["critique"] = critique
    state["score_history"] = state.get("score_history", []) + [critique["overall"]]
    state["tokens_used"] = state.get("tokens_used", 0) + tokens_total
    return state
