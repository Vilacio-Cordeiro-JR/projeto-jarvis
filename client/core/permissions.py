from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class Permissions:
    allowed_apps: list[str]
    allowed_roots: list[str]
    allowed_domains: list[str]
    sensitive_actions: list[str]


def load_permissions() -> Permissions:
    root = Path(__file__).resolve().parents[2]
    permissions_path = root / "config" / "permissions.yaml"
    if not permissions_path.exists():
        raise FileNotFoundError(
            "Missing config/permissions.yaml. Copy config/permissions.example.yaml and adjust values."
        )
    data = _load_yaml(permissions_path)
    return Permissions(
        allowed_apps=list(data.get("allowed_apps", [])),
        allowed_roots=list(data.get("allowed_roots", [])),
        allowed_domains=list(data.get("allowed_domains", [])),
        sensitive_actions=list(data.get("sensitive_actions", [])),
    )


def _load_yaml(path: Path) -> dict[str, Any]:
    content = path.read_text(encoding="utf-8")
    return yaml.safe_load(content) or {}
