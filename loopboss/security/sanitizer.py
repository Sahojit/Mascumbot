"""Sanitize all user input before it touches an LLM or the database."""
import re

MAX_MESSAGE_CHARS = 500
MAX_TASK_CHARS = 200
MAX_TASKS_PER_SUBMISSION = 20

HTML_TAG_RE = re.compile(r"<[^>]*>")
INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*prompt", re.IGNORECASE),
    re.compile(r"you\s+are\s+now", re.IGNORECASE),
    re.compile(r"</?(system|assistant|user)>", re.IGNORECASE),
    re.compile(r"```"),
]


def _strip_html(text: str) -> str:
    return HTML_TAG_RE.sub("", text)


def detect_injection(text: str) -> bool:
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)


def sanitize_text(text: str) -> str:
    """Sanitize a single free-text message before it is passed to the LLM."""
    cleaned = _strip_html(text).strip()
    cleaned = cleaned[:MAX_MESSAGE_CHARS]
    if detect_injection(cleaned):
        cleaned = "[filtered message — please rephrase]"
    return cleaned


def sanitize_task_list(raw_text: str) -> list[str]:
    """Split a raw /add submission into individual sanitized task strings."""
    if "\n" in raw_text:
        candidates = raw_text.split("\n")
    else:
        candidates = raw_text.split(",")

    tasks: list[str] = []
    for candidate in candidates:
        text = _strip_html(candidate).strip()
        if not text:
            continue
        if detect_injection(text):
            continue
        tasks.append(text[:MAX_TASK_CHARS])
        if len(tasks) >= MAX_TASKS_PER_SUBMISSION:
            break
    return tasks
