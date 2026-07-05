"""Generate contextual AI responses for freetext messages and stuck intent."""
from core.llm_client import call_llm, parse_json_response

MAX_RESPONSE_WORDS = 150

STUCK_SYSTEM_PROMPT = """The user is stuck on a micro-step. Break that ONE step into 3 even smaller,
more approachable steps. LoopBoss is a nudger, not a chatbot — be brief and practical.

Respond ONLY with valid JSON:
{"steps": ["smaller step 1", "smaller step 2", "smaller step 3"]}"""

FREETEXT_SYSTEM_PROMPT = """You are LoopBoss, a friendly accountability nudger — not a chatbot.
The user sent a free-text message while working on a task. In under 150 words:
1. Acknowledge what they said in one sentence.
2. Gently redirect them back to their current task.
Never lecture or be preachy."""


def generate_stuck_breakdown(current_step: str, sanitized_context: str) -> list[str]:
    prompt = f"Current step: {current_step}\nUser's message: {sanitized_context}"
    text, _tokens = call_llm(STUCK_SYSTEM_PROMPT, prompt, temperature=0.8)
    parsed = parse_json_response(text)
    steps = parsed.get("steps") if parsed else None
    if not steps or len(steps) != 3:
        return [
            f"Set a 5-minute timer and just look at: {current_step}",
            f"Do the smallest possible piece of: {current_step}",
            "Tell LoopBoss when that small piece is done",
        ]
    return steps


def generate_freetext_response(sanitized_message: str, current_step: str) -> str:
    prompt = f"User's message: {sanitized_message}\nTheir current step: {current_step}"
    text, _tokens = call_llm(FREETEXT_SYSTEM_PROMPT, prompt, temperature=0.8, max_tokens=300)
    words = text.split()
    if len(words) > MAX_RESPONSE_WORDS:
        text = " ".join(words[:MAX_RESPONSE_WORDS]) + "..."
    return text
