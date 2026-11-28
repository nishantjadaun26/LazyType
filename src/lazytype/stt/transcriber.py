"""faster-whisper STT transcriber with CUDA->CPU fallback."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Any, Protocol

from lazytype.config import STTConfig
from lazytype.stt.guards import compute_rms, is_hallucination

logger = logging.getLogger(__name__)


class TranscriberBackend(Protocol):
    """Interface for speech-to-text transcription."""

    def transcribe(self, audio_pcm: bytes) -> str:
        """Transcribe 16 kHz int16 mono PCM bytes to text."""
        ...


def _register_nvidia_dll_dirs() -> None:
    """Add pip-installed nvidia/*/bin directories to DLL search path on Windows."""
    if sys.platform != "win32":
        return
    for site_dir in sys.path:
        nvidia_dir = Path(site_dir) / "nvidia"
        if not nvidia_dir.is_dir():
            continue
        for bin_dir in nvidia_dir.glob("*/bin"):
            if bin_dir.is_dir():
                os.add_dll_directory(str(bin_dir))
                os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")


class FasterWhisperTranscriber:
    """Resident faster-whisper model with automatic CUDA-to-CPU fallback."""

    def __init__(self, config: STTConfig, *, sample_rate: int = 16000) -> None:
        self._config = config
        self._sample_rate = sample_rate
        self._model: Any = self._load_model()

    def _load_model(self) -> Any:
        from faster_whisper import WhisperModel

        if self._config.device == "cuda":
            _register_nvidia_dll_dirs()
            try:
                model = WhisperModel(
                    self._config.model,
                    device="cuda",
                    compute_type=self._config.compute_type,
                )
                logger.info(
                    "Loaded STT model %s on cuda (%s)",
                    self._config.model,
                    self._config.compute_type,
                )
                return model
            except Exception as exc:
                logger.warning(
                    "CUDA STT init failed (%s); falling back to %s on cpu (%s)",
                    exc,
                    self._config.fallback_model,
                    self._config.fallback_compute_type,
                )

        model = WhisperModel(
            self._config.fallback_model,
            device="cpu",
            compute_type=self._config.fallback_compute_type,
        )
        logger.info(
            "Loaded STT model %s on cpu (%s)",
            self._config.fallback_model,
            self._config.fallback_compute_type,
        )
        return model

    def transcribe(self, audio_pcm: bytes) -> str:
        """Transcribe int16 PCM bytes and filter hallucinations."""
        if not audio_pcm:
            return ""
        import numpy as np

        audio = np.frombuffer(audio_pcm, dtype=np.int16).astype(np.float32) / 32768.0
        duration_s = len(audio) / float(self._sample_rate)
        rms = compute_rms(audio_pcm)

        segments, _ = self._model.transcribe(
            audio,
            language=self._config.language,
            beam_size=self._config.beam_size,
            condition_on_previous_text=False,
            vad_filter=False,
        )
        text = " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()
        if is_hallucination(text, duration_s=duration_s, rms_energy=rms):
            logger.debug("Filtered potential hallucination (duration=%.2fs)", duration_s)
            return ""
        return text
