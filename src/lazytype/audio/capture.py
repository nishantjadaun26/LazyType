"""Microphone audio capture using sounddevice."""

from __future__ import annotations

import logging
import queue
from collections.abc import Callable
from typing import Any, Protocol

logger = logging.getLogger(__name__)


class AudioStream(Protocol):
    """Interface for a start/stoppable audio input stream."""

    @property
    def is_active(self) -> bool:
        """Return True if the stream is currently open and capturing."""
        ...

    def start(self) -> None:
        """Open and start capturing audio frames."""
        ...

    def stop(self) -> None:
        """Stop and fully close the audio stream."""
        ...


class SoundDeviceCapture:
    """Captures 16 kHz mono int16 512-sample frames into a bounded queue.

    The audio callback only enqueues raw frame bytes; on queue overflow it logs
    a warning and invokes ``on_overflow`` so the segmenter can discard the
    in-progress utterance.
    """

    def __init__(
        self,
        frame_queue: queue.Queue[bytes],
        *,
        sample_rate: int = 16000,
        frame_samples: int = 512,
        device: str | int | None = None,
        on_overflow: Callable[[], None] | None = None,
    ) -> None:
        self._frame_queue = frame_queue
        self._sample_rate = sample_rate
        self._frame_samples = frame_samples
        self._device = None if device in (None, "default") else device
        self._on_overflow = on_overflow
        self._stream: Any = None
        self.overflow_count = 0

    @property
    def is_active(self) -> bool:
        """Return True if the underlying sounddevice stream is active."""
        return self._stream is not None and bool(self._stream.active)

    def _callback(self, indata: Any, frames: int, time_info: Any, status: Any) -> None:
        if status:
            logger.warning("Audio input status flag: %s", status)
        try:
            self._frame_queue.put_nowait(bytes(indata))
        except queue.Full:
            self.overflow_count += 1
            logger.warning("Frame queue overflow (count=%d); dropping frame", self.overflow_count)
            if self._on_overflow is not None:
                self._on_overflow()

    def start(self) -> None:
        """Open and start the sounddevice InputStream."""
        if self._stream is not None:
            return
        import sounddevice as sd

        self._stream = sd.RawInputStream(
            samplerate=self._sample_rate,
            blocksize=self._frame_samples,
            device=self._device,
            channels=1,
            dtype="int16",
            callback=self._callback,
        )
        self._stream.start()
        logger.info(
            "Audio capture started (rate=%d, frame_samples=%d)",
            self._sample_rate,
            self._frame_samples,
        )

    def stop(self) -> None:
        """Stop and close the sounddevice InputStream (OS mic indicator off)."""
        if self._stream is None:
            return
        try:
            self._stream.stop()
            self._stream.close()
        finally:
            self._stream = None
        logger.info("Audio capture stopped")
