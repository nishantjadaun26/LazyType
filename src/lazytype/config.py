"""Configuration loading and validation for LazyType."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar

T = TypeVar("T")

VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})


@dataclass(frozen=True, slots=True)
class AudioConfig:
    """Audio capture and VAD segmentation settings."""

    sample_rate: int = 16000
    frame_samples: int = 512
    device: str = "default"
    pre_roll_ms: int = 300
    min_speech_ms: int = 250
    endpoint_silence_ms: int = 700
    max_segment_ms: int = 15000

    def validate(self) -> None:
        if self.sample_rate != 16000:
            raise ValueError(f"audio.sample_rate must be 16000, got {self.sample_rate}")
        if self.frame_samples != 512:
            raise ValueError(f"audio.frame_samples must be 512, got {self.frame_samples}")
        if not (600 <= self.endpoint_silence_ms <= 1000):
            raise ValueError(
                "audio.endpoint_silence_ms must be between 600 and 1000, "
                f"got {self.endpoint_silence_ms}"
            )
        if self.pre_roll_ms < 0:
            raise ValueError(f"audio.pre_roll_ms must be >= 0, got {self.pre_roll_ms}")
        if self.min_speech_ms <= 0:
            raise ValueError(f"audio.min_speech_ms must be > 0, got {self.min_speech_ms}")
        if self.max_segment_ms < self.min_speech_ms:
            raise ValueError("audio.max_segment_ms must be >= audio.min_speech_ms")


@dataclass(frozen=True, slots=True)
class STTConfig:
    """Speech-to-text model settings."""

    model: str = "distil-large-v3"
    device: str = "cuda"
    compute_type: str = "float16"
    fallback_model: str = "small.en"
    fallback_compute_type: str = "int8"
    language: str = "en"
    beam_size: int = 1

    def validate(self) -> None:
        if not self.model:
            raise ValueError("stt.model must not be empty")
        if self.beam_size < 1:
            raise ValueError(f"stt.beam_size must be >= 1, got {self.beam_size}")


@dataclass(frozen=True, slots=True)
class UIConfig:
    """Hotkey and tray UI settings."""

    hotkey: str = "<ctrl>+<shift>+<space>"

    def validate(self) -> None:
        if not self.hotkey.strip():
            raise ValueError("ui.hotkey must not be empty")


@dataclass(frozen=True, slots=True)
class InjectConfig:
    """Clipboard and text injection settings."""

    paste_delay_ms: int = 120

    def validate(self) -> None:
        if self.paste_delay_ms < 0:
            raise ValueError(f"inject.paste_delay_ms must be >= 0, got {self.paste_delay_ms}")


@dataclass(frozen=True, slots=True)
class LoggingConfig:
    """Logging settings."""

    level: str = "INFO"

    def validate(self) -> None:
        if self.level.upper() not in VALID_LOG_LEVELS:
            raise ValueError(
                f"logging.level must be one of {sorted(VALID_LOG_LEVELS)}, got {self.level!r}"
            )


@dataclass(frozen=True, slots=True)
class LazyTypeConfig:
    """Top-level LazyType configuration."""

    audio: AudioConfig = field(default_factory=AudioConfig)
    stt: STTConfig = field(default_factory=STTConfig)
    ui: UIConfig = field(default_factory=UIConfig)
    inject: InjectConfig = field(default_factory=InjectConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    def validate(self) -> None:
        self.audio.validate()
        self.stt.validate()
        self.ui.validate()
        self.inject.validate()
        self.logging.validate()


def default_config_path() -> Path:
    """Return the default per-user config path (%APPDATA%\\LazyType\\config.toml)."""
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else Path.home()
    return base / "LazyType" / "config.toml"


def _build_section(cls: type[T], raw: dict[str, Any] | None) -> T:
    if not raw:
        return cls()
    return cls(**raw)


def load_config(path: Path | None = None) -> LazyTypeConfig:
    """Load and validate configuration from TOML, falling back to defaults if missing."""
    target = path if path is not None else default_config_path()
    if not target.exists():
        cfg = LazyTypeConfig()
        cfg.validate()
        return cfg

    with target.open("rb") as f:
        data = tomllib.load(f)

    cfg = LazyTypeConfig(
        audio=_build_section(AudioConfig, data.get("audio")),
        stt=_build_section(STTConfig, data.get("stt")),
        ui=_build_section(UIConfig, data.get("ui")),
        inject=_build_section(InjectConfig, data.get("inject")),
        logging=_build_section(LoggingConfig, data.get("logging")),
    )
    cfg.validate()
    return cfg
