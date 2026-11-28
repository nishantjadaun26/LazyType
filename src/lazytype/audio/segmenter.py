"""Utterance segmenter state machine and queue worker."""

from __future__ import annotations

import contextlib
import logging
import math
import queue
from collections import deque

from lazytype.audio.vad import VADBackend

logger = logging.getLogger(__name__)


def _ms_to_frames(ms: int, frame_ms: float) -> int:
    return max(0, math.ceil(ms / frame_ms))


class Segmenter:
    """Builds complete utterances from 32 ms audio frames using VAD.

    - Keeps a rolling pre-roll buffer (~300 ms) before speech starts.
    - Rejects short bursts (< min_speech_ms, e.g. clicks/coughs).
    - Emits an utterance after endpoint_silence_ms of trailing silence.
    - Force-slices utterances at max_segment_ms.
    """

    def __init__(
        self,
        vad: VADBackend,
        *,
        sample_rate: int = 16000,
        frame_samples: int = 512,
        pre_roll_ms: int = 300,
        min_speech_ms: int = 250,
        endpoint_silence_ms: int = 700,
        max_segment_ms: int = 15000,
    ) -> None:
        self._vad = vad
        frame_ms = (frame_samples / sample_rate) * 1000.0
        self._pre_roll_frames = _ms_to_frames(pre_roll_ms, frame_ms)
        self._min_speech_frames = max(1, _ms_to_frames(min_speech_ms, frame_ms))
        self._endpoint_silence_frames = max(1, _ms_to_frames(endpoint_silence_ms, frame_ms))
        self._max_segment_frames = max(
            self._min_speech_frames, _ms_to_frames(max_segment_ms, frame_ms)
        )

        self._pre_roll: deque[bytes] = deque(maxlen=self._pre_roll_frames)
        self._buffer: list[bytes] = []
        self._in_speech = False
        self._speech_frames = 0
        self._silence_frames = 0

    def discard_current(self) -> None:
        """Discard any in-progress utterance (e.g. on frame queue overflow)."""
        self._pre_roll.clear()
        self._buffer.clear()
        self._in_speech = False
        self._speech_frames = 0
        self._silence_frames = 0
        self._vad.reset()

    def _emit_and_reset(self) -> bytes | None:
        utterance = (
            b"".join(self._buffer) if self._speech_frames >= self._min_speech_frames else None
        )
        self._pre_roll.clear()
        self._buffer.clear()
        self._in_speech = False
        self._speech_frames = 0
        self._silence_frames = 0
        self._vad.reset()
        return utterance

    def process_frame(self, frame: bytes) -> bytes | None:
        """Process one 32 ms frame; return completed utterance bytes or None."""
        is_speech = self._vad.is_speech(frame)

        if not self._in_speech:
            if is_speech:
                self._in_speech = True
                self._buffer.extend(self._pre_roll)
                self._pre_roll.clear()
                self._buffer.append(frame)
                self._speech_frames = 1
                self._silence_frames = 0
                if len(self._buffer) >= self._max_segment_frames:
                    return self._emit_and_reset()
            else:
                self._pre_roll.append(frame)
            return None

        self._buffer.append(frame)
        if is_speech:
            self._speech_frames += 1
            self._silence_frames = 0
        else:
            self._silence_frames += 1
            if self._silence_frames >= self._endpoint_silence_frames:
                return self._emit_and_reset()

        if len(self._buffer) >= self._max_segment_frames:
            return self._emit_and_reset()

        return None

    def flush(self) -> bytes | None:
        """Flush any in-progress utterance on shutdown if it meets min_speech_ms."""
        if not self._in_speech:
            return None
        return self._emit_and_reset()


def enqueue_utterance_drop_oldest(
    utterance_queue: queue.Queue[bytes], utterance: bytes
) -> None:
    """Enqueue an utterance, dropping the oldest item if the queue is full."""
    try:
        utterance_queue.put_nowait(utterance)
    except queue.Full:
        with contextlib.suppress(queue.Empty):
            utterance_queue.get_nowait()
        utterance_queue.put_nowait(utterance)
        logger.warning("Utterance queue full; dropped oldest utterance")
