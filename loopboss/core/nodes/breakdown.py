"""Breakdown node — runs after convergence, splits winning_task into exactly 3 micro-steps."""
import logging

from core.llm_client import call_llm, parse_json_response
from core.state import GraphState

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You break a task into exactly 3 micro-steps. Each step must be:
- specific and actionable
- completable in under 30 minutes
- Step 1 must be so small and easy that starting feels effortless

Respond ONLY with valid JSON:
{"steps": ["step 1", "step 2", "step 3"]}"""

FALLBACK_STEPS_TEMPLATE = [
    "Start a timer for {task}",
    "Do {task}",
    "Mark {task} as done",
]


def breakdown_node(state: GraphState) -> GraphState:
    task = state["winning_task"].get("task", "")
    prompt = f"Task: {task}\n\nBreak this into exactly 3 micro-steps."

    text, tokens = call_llm(SYSTEM_PROMPT, prompt, temperature=0.6)
    parsed = parse_json_response(text)

    steps = parsed.get("steps") if parsed else None
    if not steps or len(steps) != 3:
        logger.warning("Breakdown fell back to timer template for task: %s", task)
        steps = [s.format(task=task) for s in FALLBACK_STEPS_TEMPLATE]

    state["micro_steps"] = steps
    state["current_step_index"] = 0
    state["tokens_used"] = state.get("tokens_used", 0) + tokens
    return state
