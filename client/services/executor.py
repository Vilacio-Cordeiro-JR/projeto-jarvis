from __future__ import annotations

import platform
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from client.core.permissions import Permissions


@dataclass(frozen=True)
class ExecutionResult:
    status: str
    detail: str
    data: dict[str, Any] | None = None


class CommandExecutor:
    def __init__(self, permissions: Permissions) -> None:
        self._permissions = permissions

    def execute(self, name: str, arguments: dict[str, Any]) -> ExecutionResult:
        if name == "system.status":
            return self._system_status()
        if name == "system.time":
            return self._system_time()
        if name == "apps.open":
            return self._apps_open(arguments)
        if name == "files.list":
            return self._files_list(arguments)
        if name == "web.open_url":
            return self._web_open_url(arguments)
        return ExecutionResult(status="error", detail=f"Unknown command: {name}")

    def _system_status(self) -> ExecutionResult:
        info = {
            "os": platform.system(),
            "os_version": platform.version(),
            "machine": platform.machine(),
        }
        return ExecutionResult(status="ok", detail="System status collected.", data=info)

    def _system_time(self) -> ExecutionResult:
        return ExecutionResult(
            status="ok",
            detail="Current time retrieved.",
            data={"iso": datetime.now().isoformat()},
        )

    def _apps_open(self, arguments: dict[str, Any]) -> ExecutionResult:
        name = str(arguments.get("name", "")).strip()
        if not name:
            return ExecutionResult(status="error", detail="Missing app name.")
        if name not in self._permissions.allowed_apps:
            return ExecutionResult(status="denied", detail="App not allowed by whitelist.")
        try:
            subprocess.Popen([name], shell=False)
            return ExecutionResult(status="ok", detail=f"App started: {name}")
        except Exception as exc:  # noqa: BLE001
            return ExecutionResult(status="error", detail=f"Failed to start app: {exc}")

    def _files_list(self, arguments: dict[str, Any]) -> ExecutionResult:
        path_str = str(arguments.get("path", "")).strip()
        if not path_str:
            return ExecutionResult(status="error", detail="Missing path.")
        path = Path(path_str).expanduser().resolve()
        if not self._is_allowed_root(path):
            return ExecutionResult(status="denied", detail="Path not allowed by whitelist.")
        if not path.exists() or not path.is_dir():
            return ExecutionResult(status="error", detail="Path does not exist or is not a directory.")
        files = [p.name for p in path.iterdir()]
        return ExecutionResult(status="ok", detail="Files listed.", data={"files": files})

    def _web_open_url(self, arguments: dict[str, Any]) -> ExecutionResult:
        url = str(arguments.get("url", "")).strip()
        if not url:
            return ExecutionResult(status="error", detail="Missing url.")
        if not self._is_allowed_domain(url):
            return ExecutionResult(status="denied", detail="Domain not allowed by whitelist.")
        try:
            subprocess.Popen(["cmd", "/c", "start", url], shell=False)
            return ExecutionResult(status="ok", detail="URL opened in default browser.")
        except Exception as exc:  # noqa: BLE001
            return ExecutionResult(status="error", detail=f"Failed to open URL: {exc}")

    def _is_allowed_root(self, path: Path) -> bool:
        allowed = [Path(root).expanduser().resolve() for root in self._permissions.allowed_roots]
        return any(str(path).startswith(str(root)) for root in allowed)

    def _is_allowed_domain(self, url: str) -> bool:
        netloc = urlparse(url).netloc.lower()
        if not netloc:
            return False
        for domain in self._permissions.allowed_domains:
            domain = domain.lower()
            if netloc == domain or netloc.endswith("." + domain):
                return True
        return False
