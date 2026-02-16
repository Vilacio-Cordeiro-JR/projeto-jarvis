from __future__ import annotations

import json

from client.core.permissions import load_permissions
from client.core.settings import ClientSettings
from client.services.backend_client import BackendClient
from client.services.executor import CommandExecutor


def run_console() -> None:
    settings = ClientSettings.from_env()
    permissions = load_permissions()
    backend = BackendClient(settings=settings)
    executor = CommandExecutor(permissions=permissions)

    print("Jarvis client running. Type 'exit' to quit.")
    while True:
        message = input("You: ").strip()
        if not message:
            continue
        if message.lower() in {"exit", "quit"}:
            break

        decision = backend.decide(message)
        if decision.reply:
            print(f"Jarvis: {decision.reply}")
            continue

        if decision.tool_call:
            name = decision.tool_call.get("name", "")
            arguments = decision.tool_call.get("arguments", {})
            result = executor.execute(name, arguments)
            print("Jarvis: tool execution result")
            print(json.dumps(result.__dict__, indent=2))
            backend.report_execution(name, result.__dict__)
            continue

        print("Jarvis: no response returned.")


if __name__ == "__main__":
    run_console()
