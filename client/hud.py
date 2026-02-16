from __future__ import annotations

import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import scrolledtext

from client.core.permissions import load_permissions
from client.core.settings import ClientSettings
from client.services.audio import AudioService
from client.services.backend_client import BackendClient
from client.services.executor import CommandExecutor


class JarvisHud:
    def __init__(self) -> None:
        settings = ClientSettings.from_env()
        permissions = load_permissions()
        self._backend = BackendClient(settings=settings)
        self._executor = CommandExecutor(permissions=permissions)
        self._audio = AudioService(
            sample_rate=settings.audio_sample_rate,
            channels=settings.audio_channels,
        )
        self._record_seconds = settings.audio_record_seconds

        self._root = tk.Tk()
        self._root.title("Jarvis HUD")
        self._root.geometry("720x480")

        self._output = scrolledtext.ScrolledText(self._root, state="disabled", wrap=tk.WORD)
        self._output.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        self._input_frame = tk.Frame(self._root)
        self._input_frame.pack(fill=tk.X, padx=12, pady=(0, 12))

        self._input = tk.Entry(self._input_frame)
        self._input.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._input.bind("<Return>", self._on_send)

        self._send_button = tk.Button(self._input_frame, text="Send", command=self._on_send)
        self._send_button.pack(side=tk.LEFT, padx=(8, 0))

        self._listen_button = tk.Button(self._input_frame, text="Listen", command=self._on_listen)
        self._listen_button.pack(side=tk.LEFT, padx=(8, 0))

        self._auto_speak = tk.BooleanVar(value=True)
        self._auto_speak_checkbox = tk.Checkbutton(
            self._input_frame,
            text="Auto speak",
            variable=self._auto_speak,
        )
        self._auto_speak_checkbox.pack(side=tk.LEFT, padx=(8, 0))

        self._append("Jarvis HUD ready. Type your message.")

    def run(self) -> None:
        self._root.mainloop()

    def _append(self, text: str) -> None:
        self._output.configure(state="normal")
        self._output.insert(tk.END, text + "\n")
        self._output.configure(state="disabled")
        self._output.see(tk.END)

    def _on_send(self, _event: object | None = None) -> None:
        message = self._input.get().strip()
        if not message:
            return
        self._input.delete(0, tk.END)
        self._append(f"You: {message}")
        thread = threading.Thread(target=self._process_message, args=(message,), daemon=True)
        thread.start()

    def _process_message(self, message: str) -> None:
        try:
            decision = self._backend.decide(message)
            if decision.reply:
                self._queue_append(f"Jarvis: {decision.reply}")
                if self._auto_speak.get():
                    self._speak_text(decision.reply)
                return

            if decision.tool_call:
                name = decision.tool_call.get("name", "")
                arguments = decision.tool_call.get("arguments", {})
                result = self._executor.execute(name, arguments)
                payload = json.dumps(result.__dict__, indent=2)
                self._backend.report_execution(name, result.__dict__)
                self._queue_append("Jarvis: tool execution result")
                self._queue_append(payload)
                return

            self._queue_append("Jarvis: no response returned.")
        except Exception as exc:  # noqa: BLE001
            self._queue_append(f"Jarvis error: {exc}")

    def _on_listen(self) -> None:
        self._set_listen_enabled(False)
        thread = threading.Thread(target=self._capture_and_process_audio, daemon=True)
        thread.start()

    def _capture_and_process_audio(self) -> None:
        audio_path: Path | None = None
        trimmed_path: Path | None = None
        try:
            self._queue_append("Listening...")
            audio_path = self._audio.record_wav(self._record_seconds)
            segments = self._backend.speech_vad(audio_path)
            if segments:
                segment = segments[0]
                trimmed_path = self._audio.trim_wav(
                    audio_path,
                    int(segment.get("start_ms", 0)),
                    int(segment.get("end_ms", 0)),
                )
                audio_for_transcribe = trimmed_path
            else:
                audio_for_transcribe = audio_path

            text = self._backend.speech_transcribe(audio_for_transcribe)
            if text:
                self._queue_append(f"You (voice): {text}")
                self._process_message(text)
            else:
                self._queue_append("No speech detected.")
        except Exception as exc:  # noqa: BLE001
            self._queue_append(f"Speech error: {exc}")
        finally:
            if trimmed_path is not None:
                trimmed_path.unlink(missing_ok=True)
            if audio_path is not None:
                audio_path.unlink(missing_ok=True)
            self._set_listen_enabled(True)

    def _speak_text(self, text: str) -> None:
        try:
            wav_data = self._backend.speech_speak(text)
            self._audio.play_wav_bytes(wav_data)
        except Exception as exc:  # noqa: BLE001
            self._queue_append(f"TTS error: {exc}")

    def _set_listen_enabled(self, enabled: bool) -> None:
        def _update() -> None:
            self._listen_button.configure(state=tk.NORMAL if enabled else tk.DISABLED)

        self._root.after(0, _update)

    def _queue_append(self, text: str) -> None:
        self._root.after(0, lambda: self._append(text))
