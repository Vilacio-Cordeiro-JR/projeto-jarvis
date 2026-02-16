from __future__ import annotations

from typing import Any

from app.tools.definitions import tool_definitions


def get_tool_definitions() -> list[dict[str, Any]]:
    return tool_definitions()
