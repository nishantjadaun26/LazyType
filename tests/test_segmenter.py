"""Synthetic unit tests for Segmenter and utterance queue policy."""

from __future__ import annotations

import queue

from lazytype.audio.segmenter import Segmenter, enqueue_utterance_drop_oldest


class FakeVAD:
    """Deterministic VAD backend driven by frame marker bytes."""

    def __init__(self) -> None:
        self.reset_calls = 0

    def is_speech(self, frame: bytes) -> bool:
        return frame.startswith(b"\x01")

    def reset(self) -> None:
        self.reset_calls += 1


SILENCE = b"\x00" * 1024
SPEECH = b"\x01" * 1024


def test_segmenter_emits_with_preroll_after_endpoint_silence() -> None:
    vad = FakeVAD()
    seg = Segmenter(
        vad,
        pre_roll_ms=64,  # 2 frames
        min_speech_ms=64,  # 2 frames
        endpoint_silence_ms=96,  # 3 frames
        max_segment_ms=1000,
    )

    # 3 silence frames -> pre-roll holds last 2
    for _ in range(3):
        assert seg.process_frame(SILENCE) is None

    # 3 speech frames
    for _ in range(3):
        assert seg.process_frame(SPEECH) is None

    # 2 silence frames -> not yet endpoint
    assert seg.process_frame(SILENCE) is None
    assert seg.process_frame(SILENCE) is None

    # 3rd silence frame -> emits: 2 pre-roll + 3 speech + 3 silence = 8 frames
    out = seg.process_frame(SILENCE)
    assert out is not None
    assert len(out) == 8 * 1024
    assert vad.reset_calls == 1


def test_segmenter_rejects_short_burst() -> None:
    vad = FakeVAD()
    seg = Segmenter(
        vad,
        pre_roll_ms=32,
        min_speech_ms=128,  # 4 frames
        endpoint_silence_ms=64,  # 2 frames
        max_segment_ms=1000,
    )

    assert seg.process_frame(SPEECH) is None  # only 1 speech frame
    assert seg.process_frame(SILENCE) is None
    # 2nd silence frame ends segment, but < 4 speech frames -> None
    assert seg.process_frame(SILENCE) is None
    assert vad.reset_calls == 1


def test_segmenter_force_slices_at_max_segment() -> None:
    vad = FakeVAD()
    seg = Segmenter(
        vad,
        pre_roll_ms=0,
        min_speech_ms=32,
        endpoint_silence_ms=500,
        max_segment_ms=160,  # 5 frames
    )

    for _ in range(4):
        assert seg.process_frame(SPEECH) is None
    out = seg.process_frame(SPEECH)
    assert out is not None
    assert len(out) == 5 * 1024


def test_segmenter_discard_current_resets_state() -> None:
    vad = FakeVAD()
    seg = Segmenter(vad, pre_roll_ms=32, min_speech_ms=32, endpoint_silence_ms=64)

    seg.process_frame(SPEECH)
    seg.discard_current()
    assert seg.flush() is None
    assert vad.reset_calls == 1


def test_enqueue_utterance_drop_oldest() -> None:
    q: queue.Queue[bytes] = queue.Queue(maxsize=2)
    enqueue_utterance_drop_oldest(q, b"u1")
    enqueue_utterance_drop_oldest(q, b"u2")
    enqueue_utterance_drop_oldest(q, b"u3")

    assert q.get_nowait() == b"u2"
    assert q.get_nowait() == b"u3"
