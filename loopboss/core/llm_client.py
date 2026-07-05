"""Shared LLM call wrapper: HuggingFace primary, Groq fallback. Used by all graph nodes."""
import json
import logging
import os
from typing import Any, Optional

logger = logging.getLogger(__name__)

HF_MODEL = os.environ.get("HF_MODEL", "meta-llama/Meta-Llama-3-8B-Instruct")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.1-8b-instant")


def _call_huggingface(system: str, prompt: str, temperature: float, max_tokens: int) -> tuple[str, int]:
    from huggingface_hub import InferenceClient

    client = InferenceClient(token=os.environ["HUGGINGFACE_API_KEY"])
    completion = client.chat_completion(
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        model=HF_MODEL,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    text = completion.choices[0].message.content
    tokens = getattr(completion.usage, "total_tokens", 0) if completion.usage else 0
    return text, tokens


def _call_groq(system: str, prompt: str, temperature: float, max_tokens: int) -> tuple[str, int]:
    from groq import Groq

    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    text = completion.choices[0].message.content
    tokens = completion.usage.total_tokens if completion.usage else 0
    return text, tokens


def call_llm(system: str, prompt: str, temperature: float, max_tokens: int = 1024) -> tuple[str, int]:
    """Try HuggingFace first, fall back to Groq on any failure. Returns (text, tokens_used)."""
    try:
        return _call_huggingface(system, prompt, temperature, max_tokens)
    except Exception:
        logger.warning("HuggingFace call failed, falling back to Groq", exc_info=True)
        return _call_groq(system, prompt, temperature, max_tokens)


def parse_json_response(text: str) -> Optional[dict[str, Any]]:
    """Extract and parse a JSON object from a raw LLM response, tolerant of surrounding text."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
