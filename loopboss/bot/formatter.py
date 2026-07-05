"""Format all outgoing messages for Telegram MarkdownV2."""
import re

MAX_MESSAGE_LENGTH = 4096
MARKDOWNV2_SPECIAL_CHARS = r"_*[]()~`>#+-=|{}.!"


def escape_markdown_v2(text: str) -> str:
    return re.sub(f"([{re.escape(MARKDOWNV2_SPECIAL_CHARS)}])", r"\\\1", text)


def split_message(text: str, max_length: int = MAX_MESSAGE_LENGTH) -> list[str]:
    if len(text) <= max_length:
        return [text]

    chunks = []
    remaining = text
    while len(remaining) > max_length:
        split_at = remaining.rfind(". ", 0, max_length)
        if split_at == -1:
            split_at = max_length
        else:
            split_at += 1
        chunks.append(remaining[:split_at].strip())
        remaining = remaining[split_at:].strip()
    if remaining:
        chunks.append(remaining)
    return chunks


def format_morning_message(name: str, winning_task: str, reason: str, step_1: str) -> str:
    text = (
        f"🌅 Good morning {name}!\n\n"
        f"Today's focus: {winning_task}\n"
        f"Why this first: {reason}\n\n"
        f"Step 1 of 3: {step_1}\n\n"
        'Reply "done" when finished ✓'
    )
    return escape_markdown_v2(text)


def format_nudge_message(current_step: str) -> str:
    text = (
        f"👋 Hey — still working on:\n"
        f'"{current_step}"?\n\n'
        'Reply "done", "stuck", or "skip"'
    )
    return escape_markdown_v2(text)


def format_evening_message(
    completed: list[str], in_progress: list[str], moved_to_tomorrow: list[str], tomorrow_priority: str
) -> str:
    def _list_or_none(items: list[str]) -> str:
        return ", ".join(items) if items else "None"

    text = (
        "🌙 End of day summary\n\n"
        f"✅ Completed: {_list_or_none(completed)}\n"
        f"🔄 In progress: {_list_or_none(in_progress)}\n"
        f"⏳ Moved to tomorrow: {_list_or_none(moved_to_tomorrow)}\n\n"
        f"Tomorrow's top priority: {tomorrow_priority}"
    )
    return escape_markdown_v2(text)
