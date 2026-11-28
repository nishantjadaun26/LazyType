"""System diagnostics for LazyType (`doctor` and `devices` commands)."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lazytype.config import load_config


@dataclass(frozen=True, slots=True)
class CheckResult:
    """Result of a single diagnostic check."""

    name: str
    ok: bool
    detail: str
    remediation: str = ""


def check_python_version() -> CheckResult:
    """Verify Python 3.11+ is running."""
    v = sys.version_info
    ok = (v.major, v.minor) >= (3, 11)
    detail = f"Python {v.major}.{v.minor}.{v.micro}"
    remediation = "" if ok else "Install Python 3.11 or 3.12 and recreate .venv."
    return CheckResult(name="Python", ok=ok, detail=detail, remediation=remediation)


def check_config(config_path: Path | None = None) -> CheckResult:
    """Verify configuration loads and validates cleanly."""
    try:
        cfg = load_config(config_path)
        return CheckResult(
            name="Config",
            ok=True,
            detail=f"Valid (model={cfg.stt.model}, endpoint={cfg.audio.endpoint_silence_ms}ms)",
        )
    except Exception as exc:
        return CheckResult(
            name="Config",
            ok=False,
            detail=str(exc),
            remediation="Fix or remove invalid keys in %APPDATA%\\LazyType\\config.toml.",
        )


def list_audio_devices() -> list[dict[str, Any]]:
    """Return available audio input devices via sounddevice."""
    import sounddevice as sd

    devices = sd.query_devices()
    result: list[dict[str, Any]] = []
    for idx, dev in enumerate(devices):
        if int(dev.get("max_input_channels", 0)) > 0:
            result.append(
                {
                    "index": idx,
                    "name": str(dev.get("name", "Unknown")),
                    "channels": int(dev.get("max_input_channels", 0)),
                    "default_samplerate": float(dev.get("default_samplerate", 0.0)),
                }
            )
    return result


def check_audio_devices() -> CheckResult:
    """Verify sounddevice can see at least one input microphone."""
    try:
        devices = list_audio_devices()
    except ImportError:
        return CheckResult(
            name="Audio",
            ok=False,
            detail="sounddevice is not installed",
            remediation="Run: pip install -r requirements.txt",
        )
    except Exception as exc:
        return CheckResult(
            name="Audio",
            ok=False,
            detail=f"Failed to query audio devices: {exc}",
            remediation="Check Windows microphone permissions and audio drivers.",
        )

    if not devices:
        return CheckResult(
            name="Audio",
            ok=False,
            detail="No input microphones found",
            remediation="Connect a microphone and enable it in Windows Sound settings.",
        )

    return CheckResult(
        name="Audio",
        ok=True,
        detail=f"{len(devices)} input device(s) available (first: {devices[0]['name']})",
    )


def check_cuda_and_stt() -> CheckResult:
    """Verify faster-whisper and CUDA availability (with CPU fallback note)."""
    try:
        import ctranslate2
        import faster_whisper  # noqa: F401
    except ImportError as exc:
        return CheckResult(
            name="STT / CUDA",
            ok=False,
            detail=f"Missing STT dependency: {exc}",
            remediation="Run: pip install -r requirements.txt",
        )

    try:
        cuda_count = int(ctranslate2.get_cuda_device_count())
    except Exception as exc:
        return CheckResult(
            name="STT / CUDA",
            ok=True,
            detail=f"CUDA probe failed ({exc}); CPU fallback (small.en int8) will be used",
        )

    if cuda_count > 0:
        return CheckResult(
            name="STT / CUDA",
            ok=True,
            detail=f"CUDA available ({cuda_count} GPU(s)); faster-whisper ready",
        )
    return CheckResult(
        name="STT / CUDA",
        ok=True,
        detail="No CUDA GPU detected; CPU fallback (small.en int8) will be used",
        remediation="For GPU acceleration, install NVIDIA drivers and CUDA/cuDNN 12.",
    )


def run_doctor(config_path: Path | None = None) -> list[CheckResult]:
    """Run all diagnostic checks and return their results."""
    return [
        check_python_version(),
        check_config(config_path),
        check_audio_devices(),
        check_cuda_and_stt(),
    ]


def format_doctor_report(results: list[CheckResult]) -> str:
    """Format diagnostic results into a human-readable report."""
    lines: list[str] = []
    for item in results:
        status = "PASS" if item.ok else "FAIL"
        lines.append(f"[{status}] {item.name}: {item.detail}")
        if item.remediation:
            lines.append(f"       -> {item.remediation}")
    return "\n".join(lines)
