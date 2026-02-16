from __future__ import annotations

from pathlib import Path

import pytest

from client.core.permissions import Permissions
from client.services.executor import CommandExecutor


def _permissions(tmp_path: Path) -> Permissions:
    return Permissions(
        allowed_apps=["notepad"],
        allowed_roots=[str(tmp_path)],
        allowed_domains=["example.com"],
        sensitive_actions=[],
    )


def test_unknown_command(tmp_path: Path) -> None:
    executor = CommandExecutor(_permissions(tmp_path))
    result = executor.execute("unknown.command", {})
    assert result.status == "error"


def test_files_list_allowed(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    executor = CommandExecutor(_permissions(tmp_path))
    result = executor.execute("files.list", {"path": str(tmp_path)})
    assert result.status == "ok"
    assert "a.txt" in result.data["files"]


def test_files_list_denied(tmp_path: Path) -> None:
    executor = CommandExecutor(_permissions(tmp_path))
    result = executor.execute("files.list", {"path": str(Path.home())})
    assert result.status == "denied"


def test_apps_open_denied(tmp_path: Path) -> None:
    executor = CommandExecutor(_permissions(tmp_path))
    result = executor.execute("apps.open", {"name": "calc"})
    assert result.status == "denied"


def test_apps_open_allowed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    executor = CommandExecutor(_permissions(tmp_path))

    def fake_popen(*_args: object, **_kwargs: object) -> None:
        return None

    monkeypatch.setattr("client.services.executor.subprocess.Popen", fake_popen)
    result = executor.execute("apps.open", {"name": "notepad"})
    assert result.status == "ok"


def test_web_open_url_denied(tmp_path: Path) -> None:
    executor = CommandExecutor(_permissions(tmp_path))
    result = executor.execute("web.open_url", {"url": "http://bad.com"})
    assert result.status == "denied"


def test_web_open_url_allowed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    executor = CommandExecutor(_permissions(tmp_path))

    def fake_popen(*_args: object, **_kwargs: object) -> None:
        return None

    monkeypatch.setattr("client.services.executor.subprocess.Popen", fake_popen)
    result = executor.execute("web.open_url", {"url": "http://example.com"})
    assert result.status == "ok"
