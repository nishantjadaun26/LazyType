"""Voice Activity Detection (VAD) interface and Silero VAD backend."""

from __future__ import annotations

from typing import Any, Protocol


class VADBackend(Protocol):
    """Interface for frame-level speech detection."""

    def is_speech(self, frame: bytes) -> bool:
        """Return True if the 32 ms int16 PCM frame contains speech."""
        ...

    def reset(self) -> None:
        """Reset internal recurrent/stateful buffers between utterances."""
        ...


class SileroVAD:
    """Silero VAD v5 backend (ONNX) behind the VADBackend interface."""

    def __init__(self, *, sample_rate: int = 16000, threshold: float = 0.5) -> None:
        from silero_vad import load_silero_vad

        self._sample_rate = sample_rate
        self._threshold = threshold
        self._model: Any = load_silero_vad(onnx=True)

    def is_speech(self, frame: bytes) -> bool:
        """Classify a 512-sample int16 PCM frame as speech or non-speech."""
        import numpy as np
        import torch

        audio = np.frombuffer(frame, dtype=np.int16).astype(np.float32) / 32768.0
        tensor = torch.from_numpy(audio)
        prob = float(self._model(tensor, self._sample_rate).item())
        return prob >= self._threshold

    def reset(self) -> None:
        """Reset Silero VAD internal state."""
        if hasattr(self._model, "reset_states"):
            self._model.reset_states()
