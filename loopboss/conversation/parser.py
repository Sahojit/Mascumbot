"""Classify incoming messages into intent using keyword matching first (fast, no LLM cost)."""
import re

DONE_KEYWORDS = ["done", "finished", "completed", "✅", "✓", "yes", "yep", "did it"]
STUCK_KEYWORDS = ["stuck", "help", "cant", "can't", "don't know", "how", "confused", "lost"]
SKIP_KEYWORDS = ["skip", "later", "not now", "tomorrow", "next", "pass"]
SNOOZE_KEYWORDS = ["remind", "snooze", "later", "hour", "minutes", "mins"]

INTENT_ORDER = [
    ("done", DONE_KEYWORDS),
    ("stuck", STUCK_KEYWORDS),
    ("snooze", SNOOZE_KEYWORDS),
    ("skip", SKIP_KEYWORDS),
]

SNOOZE_HOURS_RE = re.compile(r"(\d+)\s*(hour|hr|minute|min)", re.IGNORECASE)


def classify_intent(message: str) -> str:
    """Returns one of: done, stuck, skip, snooze, freetext."""
    normalized = message.strip().lower()
    for intent, keywords in INTENT_ORDER:
        if any(keyword in normalized for keyword in keywords):
            return intent
    return "freetext"


def extract_snooze_duration_minutes(message: str) -> int:
    """Parse 'remind me in 2 hours' style text. Defaults to 60 minutes if unspecified."""
    match = SNOOZE_HOURS_RE.search(message.lower())
    if not match:
        return 60
    amount = int(match.group(1))
    unit = match.group(2)
    return amount * 60 if unit.startswith("h") else amount
