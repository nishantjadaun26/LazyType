"""CLI entrypoint for LazyType (`python -m lazytype`)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from lazytype.app import LazyTypeApp
from lazytype.config import load_config
from lazytype.diagnostics import format_doctor_report, list_audio_devices, run_doctor
from lazytype.logging_setup import configure_logging


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lazytype",
        description="Always-on, low-latency, local-first voice-to-text desktop agent.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to a custom config.toml file.",
    )
    sub = parser.add_subparsers(dest="command", required=False)
    sub.add_parser("run", help="Start the LazyType voice-to-text agent.")
    sub.add_parser("doctor", help="Check Python, config, microphone, and GPU/CUDA status.")
    sub.add_parser("devices", help="List available audio input devices.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the LazyType CLI and return an exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    command = args.command or "run"

    if command == "doctor":
        results = run_doctor(args.config)
        print(format_doctor_report(results))
        return 0 if all(r.ok for r in results) else 1

    if command == "devices":
        try:
            devices = list_audio_devices()
        except ImportError:
            print("sounddevice is not installed. Run: pip install -r requirements.txt")
            return 1
        except Exception as exc:
            print(f"Failed to query audio devices: {exc}")
            return 1
        if not devices:
            print("No input audio devices found.")
            return 1
        for dev in devices:
            print(
                f"[{dev['index']}] {dev['name']} "
                f"(channels={dev['channels']}, rate={dev['default_samplerate']:.0f} Hz)"
            )
        return 0

    cfg = load_config(args.config)
    configure_logging(cfg.logging.level)
    app = LazyTypeApp(cfg)
    try:
        app.run()
    except KeyboardInterrupt:
        app.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
