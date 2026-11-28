"""Unit tests for audio capture callback and overflow handling."""

from __future__ import annotations

import queue

from lazytype.audio.capture import SoundDeviceCapture


def test_callback_enqueues_frame_bytes() -> None:
    q: queue.Queue[bytes] = queue.Queue(maxsize=4)
    cap = SoundDeviceCapture(q)
    frame = b"\x01\x00" * 512

    cap._callback(frame, 512, None, None)

    assert q.qsize() == 1
    assert q.get_nowait() == frame


def test_callback_overflow_logs_and_invokes_hook() -> None:
    q: queue.Queue[bytes] = queue.Queue(maxsize=1)
    q.put_nowait(b"\x00" * 1024)
    overflow_calls = 0

    def on_overflow() -> None:
        nonlocal overflow_calls
        overflow_calls += 1

    cap = SoundDeviceCapture(q, on_overflow=on_overflow)
    cap._callback(b"\x01" * 1024, 512, None, None)

    assert cap.overflow_count == 1
    assert overflow_calls == 1


def test_stop_when_not_started_is_safe() -> None:
    q: queue.Queue[bytes] = queue.Queue(maxsize=4)
    cap = SoundDeviceCapture(q)
    assert cap.is_active is False
    cap.stop()
    assert cap.is_active is False
