"""Settings for the web app, read from the environment once."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from backend.config.env_file_loader import ROOT, ensure_loaded

DEFAULT_DATABASE = ROOT / "storage" / "winback.sqlite"


@dataclass(frozen=True)
class AppSettings:
    database_path: Path
    secure_cookies: bool
    """Must be on when the site is served over https."""
    ai_calls_per_day: int


def _positive_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    if not raw.isdigit():
        raise ValueError(f"{name} must be a whole number, not {raw!r}")
    return int(raw)


@lru_cache(maxsize=1)
def app_settings() -> AppSettings:
    ensure_loaded()
    return AppSettings(
        database_path=Path(os.environ.get("WINBACK_DATABASE_PATH") or DEFAULT_DATABASE),
        secure_cookies=os.environ.get("WINBACK_SECURE_COOKIES", "").strip() == "1",
        ai_calls_per_day=_positive_int("WINBACK_AI_CALLS_PER_DAY", 300),
    )
