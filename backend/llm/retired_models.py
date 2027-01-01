"""Models that Groq no longer offers, and what WinBack uses instead.

Without this, an old name in .env fails on every call, and WinBack falls back
to keywords without anyone noticing.
Source: https://console.groq.com/docs/deprecations
"""

from __future__ import annotations

REPLACEMENTS = {
    "llama-3.1-8b-instant": "openai/gpt-oss-120b",
    "llama-3.3-70b-versatile": "openai/gpt-oss-120b",
    "qwen/qwen3.6-27b": "openai/gpt-oss-120b",
}


def current_model(name: str, base_url: str) -> str:
    """Only for Groq: another provider may still offer the old model."""
    return REPLACEMENTS.get(name, name) if "groq.com" in base_url else name
