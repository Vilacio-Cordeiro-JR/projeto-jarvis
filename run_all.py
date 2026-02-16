from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import httpx
import uvicorn

from app.app_factory import create_app
from client.hud import JarvisHud


def _start_backend() -> uvicorn.Server:
    config = uvicorn.Config(create_app(), host="127.0.0.1", port=8000, log_level="info")
    server = uvicorn.Server(config)

    def run_server() -> None:
        server.run()

    thread = threading.Thread(target=run_server, daemon=True)
    thread.start()
    _wait_for_server(server)
    return server


def _wait_for_server(server: uvicorn.Server, timeout_seconds: float = 5.0) -> None:
    start = time.time()
    while not server.started and time.time() - start < timeout_seconds:
        time.sleep(0.05)


def _is_ollama_up(base_url: str) -> bool:
    try:
        response = httpx.get(f"{base_url}/api/tags", timeout=2.0)
        return response.status_code == 200
    except Exception:  # noqa: BLE001
        return False


def _start_ollama_if_needed() -> None:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip()
    if _is_ollama_up(base_url):
        return

    try:
        subprocess.Popen(["ollama", "serve"], shell=False)
    except FileNotFoundError:
        return

    for _ in range(40):
        if _is_ollama_up(base_url):
            return
        time.sleep(0.25)


def _ensure_permissions_file() -> None:
    root = Path(__file__).resolve().parent
    permissions_path = root / "config" / "permissions.yaml"
    example_path = root / "config" / "permissions.example.yaml"
    if permissions_path.exists():
        return
    if example_path.exists():
        shutil.copy(example_path, permissions_path)


def _ensure_env_file() -> None:
    root = Path(__file__).resolve().parent
    env_path = root / ".env"
    example_path = root / ".env.example"
    if env_path.exists():
        return
    if example_path.exists():
        shutil.copy(example_path, env_path)


def _ensure_ollama_model() -> None:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip()
    model = os.getenv("OLLAMA_MODEL", "llama3.1").strip()
    if not _is_ollama_up(base_url):
        return
    try:
        response = httpx.get(f"{base_url}/api/tags", timeout=2.0)
        if response.status_code == 200:
            data = response.json()
            models = data.get("models", [])
            names = [
                item.get("name")
                for item in models
                if isinstance(item, dict) and isinstance(item.get("name"), str)
            ]
            if model in names:
                return
    except Exception:  # noqa: BLE001
        pass

    try:
        subprocess.run(["ollama", "pull", model], check=False)
    except FileNotFoundError:
        return


def main() -> None:
    _ensure_env_file()
    _ensure_permissions_file()
    _start_ollama_if_needed()
    _ensure_ollama_model()
    server = _start_backend()
    hud = JarvisHud()
    try:
        hud.run()
    finally:
        server.should_exit = True


if __name__ == "__main__":
    main()
