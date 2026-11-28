"""Main LazyType application wiring the 4-stage voice-to-text pipeline."""

from __future__ import annotations

import logging
import queue
import threading
from typing import Protocol

from lazytype.audio.capture import AudioStream, SoundDeviceCapture
from lazytype.audio.segmenter import Segmenter, enqueue_utterance_drop_oldest
from lazytype.audio.vad import SileroVAD, VADBackend
from lazytype.config import LazyTypeConfig
from lazytype.inject.clipboard import PyperclipClipboard
from lazytype.inject.injector import ClipboardInjector, PynputKeySender
from lazytype.state import AppState, StateManager
from lazytype.stt.transcriber import FasterWhisperTranscriber, TranscriberBackend
from lazytype.ui.hotkeys import HotkeyListener
from lazytype.ui.tray import TrayController

logger = logging.getLogger(__name__)


class TextInjector(Protocol):
    """Interface for injecting transcribed text."""

    def inject(self, text: str) -> None:
        """Inject text into the focused window."""
        ...


class LazyTypeApp:
    """Coordinates audio capture, VAD segmentation, STT, injection, and UI."""

    def __init__(
        self,
        config: LazyTypeConfig,
        *,
        vad: VADBackend | None = None,
        transcriber: TranscriberBackend | None = None,
        injector: TextInjector | None = None,
        audio_stream: AudioStream | None = None,
        hotkey_listener: HotkeyListener | None = None,
        tray: TrayController | None = None,
    ) -> None:
        self._config = config
        self.state = StateManager(AppState.LISTENING)
        self.frame_queue: queue.Queue[bytes] = queue.Queue(maxsize=512)
        self.utterance_queue: queue.Queue[bytes] = queue.Queue(maxsize=8)
        self._stop_event = threading.Event()
        self._overflow_event = threading.Event()

        vad_impl = vad or SileroVAD(sample_rate=config.audio.sample_rate)
        self._segmenter = Segmenter(
            vad_impl,
            sample_rate=config.audio.sample_rate,
            frame_samples=config.audio.frame_samples,
            pre_roll_ms=config.audio.pre_roll_ms,
            min_speech_ms=config.audio.min_speech_ms,
            endpoint_silence_ms=config.audio.endpoint_silence_ms,
            max_segment_ms=config.audio.max_segment_ms,
        )
        self._transcriber = transcriber or FasterWhisperTranscriber(
            config.stt, sample_rate=config.audio.sample_rate
        )
        self._injector: TextInjector = injector or ClipboardInjector(
            PyperclipClipboard(),
            PynputKeySender(),
            paste_delay_ms=config.inject.paste_delay_ms,
        )
        self._audio: AudioStream = audio_stream or SoundDeviceCapture(
            self.frame_queue,
            sample_rate=config.audio.sample_rate,
            frame_samples=config.audio.frame_samples,
            device=config.audio.device,
            on_overflow=self._overflow_event.set,
        )
        self._hotkeys = hotkey_listener or HotkeyListener(
            config.ui.hotkey, self.toggle_pause
        )
        self._tray = tray or TrayController(
            on_toggle_pause=self.toggle_pause,
            on_quit=self.shutdown,
            initial_state=AppState.LISTENING,
        )
        self.state.subscribe(self._tray.set_state)

        self._seg_thread = threading.Thread(
            target=self._segmenter_loop, name="lazytype-segmenter", daemon=True
        )
        self._stt_thread = threading.Thread(
            target=self._transcriber_loop, name="lazytype-transcriber", daemon=True
        )

    def _segmenter_loop(self) -> None:
        while not self._stop_event.is_set():
            if self._overflow_event.is_set():
                self._overflow_event.clear()
                self._segmenter.discard_current()
            try:
                frame = self.frame_queue.get(timeout=0.1)
            except queue.Empty:
                continue
            try:
                utterance = self._segmenter.process_frame(frame)
                if utterance is not None:
                    enqueue_utterance_drop_oldest(self.utterance_queue, utterance)
            except Exception:
                logger.exception("Error in segmenter loop")
                self._segmenter.discard_current()

    def _transcriber_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                utterance = self.utterance_queue.get(timeout=0.1)
            except queue.Empty:
                continue
            if self.state.get() == AppState.PAUSED_HARD:
                continue
            self.state.set(AppState.PROCESSING)
            try:
                text = self._transcriber.transcribe(utterance)
                if text:
                    self._injector.inject(text)
            except Exception:
                logger.exception("Error during transcription or injection")
                self.state.set(AppState.ERROR)
                continue
            if self.state.get() == AppState.PROCESSING:
                self.state.set(AppState.LISTENING)

    def toggle_pause(self) -> None:
        """Toggle between LISTENING and PAUSED_HARD (fully closes mic stream)."""
        current = self.state.get()
        if current == AppState.PAUSED_HARD:
            self._audio.start()
            self.state.set(AppState.LISTENING)
            logger.info("Resumed listening")
        else:
            self._audio.stop()
            self._segmenter.discard_current()
            self.state.set(AppState.PAUSED_HARD)
            logger.info("Hard-paused listening (mic stream closed)")

    def start_workers(self) -> None:
        """Start background pipeline threads, audio capture, and hotkey listener."""
        self._seg_thread.start()
        self._stt_thread.start()
        self._audio.start()
        self._hotkeys.start()

    def run(self) -> None:
        """Start the pipeline and block on the system tray event loop."""
        self.start_workers()
        try:
            self._tray.run()
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        """Cleanly stop all pipeline components and worker threads."""
        if self._stop_event.is_set():
            return
        self._stop_event.set()
        self._hotkeys.stop()
        self._audio.stop()
        self._tray.stop()
        self._seg_thread.join(timeout=2.0)
        self._stt_thread.join(timeout=2.0)
        logger.info("LazyType shut down cleanly")
