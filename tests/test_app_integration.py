"""End-to-end mocked tests for LazyTypeApp 4-stage pipeline."""

from __future__ import annotations

import threading
import time

from lazytype.app import LazyTypeApp
from lazytype.config import AudioConfig, LazyTypeConfig
from lazytype.state import AppState


class FakeVAD:
    def is_speech(self, frame: bytes) -> bool:
        return frame.startswith(b"\x01")

    def reset(self) -> None:
        pass


class FakeTranscriber:
    def transcribe(self, audio_pcm: bytes) -> str:
        return "hello world" if audio_pcm else ""


class FakeInjector:
    def __init__(self) -> None:
        self.injected: list[str] = []
        self.done = threading.Event()

    def inject(self, text: str) -> None:
        self.injected.append(text)
        self.done.set()


class FakeAudioStream:
    def __init__(self) -> None:
        self.is_active = False
        self.starts = 0
        self.stops = 0

    def start(self) -> None:
        self.is_active = True
        self.starts += 1

    def stop(self) -> None:
        self.is_active = False
        self.stops += 1


class FakeHotkeyListener:
    def start(self) -> None:
        pass

    def stop(self) -> None:
        pass


class FakeTray:
    def __init__(self) -> None:
        self.states: list[AppState] = []

    def set_state(self, state: AppState) -> None:
        self.states.append(state)

    def run(self) -> None:
        pass

    def stop(self) -> None:
        pass


def test_app_end_to_end_pipeline_with_mocks() -> None:
    cfg = LazyTypeConfig(
        audio=AudioConfig(
            pre_roll_ms=0,
            min_speech_ms=64,
            endpoint_silence_ms=600,
            max_segment_ms=5000,
        )
    )
    injector = FakeInjector()
    audio = FakeAudioStream()
    tray = FakeTray()

    app = LazyTypeApp(
        cfg,
        vad=FakeVAD(),
        transcriber=FakeTranscriber(),
        injector=injector,
        audio_stream=audio,
        hotkey_listener=FakeHotkeyListener(),  # type: ignore[arg-type]
        tray=tray,  # type: ignore[arg-type]
    )

    app.start_workers()
    try:
        assert audio.is_active is True
        # Push 3 speech frames + 20 silence frames (~640 ms > 600 ms endpoint)
        for _ in range(3):
            app.frame_queue.put_nowait(b"\x01" * 1024)
        for _ in range(20):
            app.frame_queue.put_nowait(b"\x00" * 1024)

        assert injector.done.wait(timeout=2.0)
        assert injector.injected == ["hello world"]

        # Toggle hard pause -> closes mic stream
        app.toggle_pause()
        assert app.state.get() == AppState.PAUSED_HARD
        assert audio.is_active is False

        # Toggle resume -> reopens mic stream
        app.toggle_pause()
        assert app.state.get() == AppState.LISTENING
        assert audio.is_active is True
        time.sleep(0.05)
    finally:
        app.shutdown()
