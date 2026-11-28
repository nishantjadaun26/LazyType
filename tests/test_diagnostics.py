"""Unit tests for diagnostics and CLI entrypoint."""

from __future__ import annotations

from pathlib import Path

from lazytype.__main__ import main
from lazytype.diagnostics import (
    CheckResult,
    check_config,
    check_python_version,
    format_doctor_report,
)


def test_check_python_version_passes() -> None:
    res = check_python_version()
    assert res.ok is True
    assert "Python 3." in res.detail


def test_check_config_with_valid_file(tmp_path: Path) -> None:
    cfg = tmp_path / "config.toml"
    cfg.write_text("[audio]\nendpoint_silence_ms = 750\n", encoding="utf-8")
    res = check_config(cfg)
    assert res.ok is True
    assert "750ms" in res.detail


def test_check_config_with_invalid_file(tmp_path: Path) -> None:
    cfg = tmp_path / "bad.toml"
    cfg.write_text("[audio]\nsample_rate = 8000\n", encoding="utf-8")
    res = check_config(cfg)
    assert res.ok is False
    assert res.remediation


def test_format_doctor_report() -> None:
    report = format_doctor_report(
        [
            CheckResult(name="Python", ok=True, detail="Python 3.11.0"),
            CheckResult(name="Audio", ok=False, detail="No mic", remediation="Plug in mic"),
        ]
    )
    assert "[PASS] Python: Python 3.11.0" in report
    assert "[FAIL] Audio: No mic" in report
    assert "-> Plug in mic" in report


def test_cli_run_invokes_app(tmp_path: Path, monkeypatch: object) -> None:
    from unittest.mock import MagicMock

    import lazytype.__main__ as cli

    mock_app = MagicMock()
    monkeypatch.setattr(cli, "LazyTypeApp", lambda _cfg: mock_app)  # type: ignore[attr-defined]
    cfg = tmp_path / "config.toml"
    assert main(["--config", str(cfg), "run"]) == 0
    mock_app.run.assert_called_once()
