from __future__ import annotations

from pathlib import Path

DEFAULT_SYSTEM_PROMPT = "You are Jarvis, a technical assistant."


def load_system_prompt(path: Path) -> str:
    if not path.exists():
        return DEFAULT_SYSTEM_PROMPT
    return path.read_text(encoding="utf-8").strip()
