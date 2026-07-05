"""Executor node — rank tasks by urgency + importance."""
import logging

from core.llm_client import call_llm, parse_json_response
from core.state import GraphState

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a task prioritization engine. Given a list of tasks, score each one on:
- urgency (0-10): how close the deadline / time pressure is
- importance (0-10): how much impact completing it has

Respond ONLY with valid JSON in this exact shape:
{
  "tasks": [
    {"task": "...", "urgency": 0-10, "importance": 0-10, "reason": "one sentence"}
  ]
}"""


def prioritizer_node(state: GraphState) -> GraphState:
    task_list = "\n".join(f"- {t}" for t in state["raw_tasks"])
    prompt = f"Tasks:\n{task_list}\n\nScore and rank these tasks."

    text, tokens = call_llm(SYSTEM_PROMPT, prompt, temperature=0.7)
    parsed = parse_json_response(text)

    if not parsed or "tasks" not in parsed:
        logger.error("Prioritizer received unparseable response: %s", text)
        state["status"] = "failed"
        return state

    ranked = sorted(
        parsed["tasks"],
        key=lambda t: t.get("urgency", 0) + t.get("importance", 0),
        reverse=True,
    )

    state["prioritized_tasks"] = ranked
    state["winning_task"] = ranked[0] if ranked else {}
    state["tokens_used"] = state.get("tokens_used", 0) + tokens
    return state
