"""Hallucination guards for Whisper STT output."""

from __future__ import annotations

import array
import math
import re

_COMMON_HALLUCINATIONS = frozenset(
    {
        "thank you",
        "thank you.",
        "thanks",
        "thanks.",
        "you",
        "you.",
        "bye",
        "bye.",
        "thank you for watching",
        "thank you for watching.",
        "thanks for watching",
        "thanks for watching.",
    }
)

_REPEATED_NGRAM_RE = re.compile(r"\b(\w+(?:\s+\w+)?)(?:\s+\1){2,}\b", re.IGNORECASE)


def compute_rms(pcm_int16: bytes) -> float:
    """Compute normalized RMS energy in [0.0, 1.0] for int16 PCM bytes."""
    if len(pcm_int16) < 2:
        return 0.0
    samples = array.array("h")
    samples.frombytes(pcm_int16[: len(pcm_int16) - (len(pcm_int16) % 2)])
    if not samples:
        return 0.0
    mean_sq = sum(s * s for s in samples) / len(samples)
    return math.sqrt(mean_sq) / 32768.0


def is_hallucination(
    text: str,
    *,
    duration_s: float = 0.0,
    rms_energy: float = 1.0,
) -> bool:
    """Return True if the transcript looks like a Whisper hallucination."""
    cleaned = text.strip()
    if not cleaned:
        return True

    lowered = cleaned.lower()
    if lowered in _COMMON_HALLUCINATIONS and (duration_s < 1.5 or rms_energy < 0.02):
        return True

    return bool(_REPEATED_NGRAM_RE.search(cleaned))
