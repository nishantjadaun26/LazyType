"""Unit tests for STT hallucination guards."""

from __future__ import annotations

import struct

from lazytype.stt.guards import compute_rms, is_hallucination


def test_compute_rms_silence_and_tone() -> None:
    silence = b"\x00\x00" * 512
    assert compute_rms(silence) == 0.0

    loud = struct.pack("<512h", *([16384] * 512))
    rms = compute_rms(loud)
    assert 0.49 < rms < 0.51


def test_is_hallucination_empty_and_whitespace() -> None:
    assert is_hallucination("") is True
    assert is_hallucination("   \n ") is True


def test_is_hallucination_common_short_or_quiet() -> None:
    assert is_hallucination("Thank you.", duration_s=0.8, rms_energy=0.05) is True
    assert is_hallucination("you", duration_s=2.0, rms_energy=0.005) is True
    # Legitimate longer & loud speech should pass
    assert is_hallucination("Thank you.", duration_s=2.0, rms_energy=0.1) is False


def test_is_hallucination_repeated_ngrams() -> None:
    assert is_hallucination("hello hello hello") is True
    assert is_hallucination("the cat the cat the cat") is True
    assert is_hallucination("This is a normal sentence.") is False
