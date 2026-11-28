"""Unit tests for config loading/validation and StateManager."""

from __future__ import annotations

from pathlib import Path

import pytest

from lazytype.config import LazyTypeConfig, load_config
from lazytype.state import AppState, StateManager


def test_load_config_defaults_when_missing(tmp_path: Path) -> None:
    cfg = load_config(tmp_path / "nonexistent.toml")
    assert cfg == LazyTypeConfig()
    assert cfg.audio.sample_rate == 16000
    assert cfg.audio.frame_samples == 512
    assert cfg.audio.endpoint_silence_ms == 700
    assert cfg.stt.model == "distil-large-v3"


def test_load_config_overrides_from_toml(tmp_path: Path) -> None:
    cfg_file = tmp_path / "config.toml"
    cfg_file.write_text(
        '[audio]\nendpoint_silence_ms = 850\n[stt]\nlanguage = "fr"\n',
        encoding="utf-8",
    )
    cfg = load_config(cfg_file)
    assert cfg.audio.endpoint_silence_ms == 850
    assert cfg.stt.language == "fr"
    assert cfg.ui.hotkey == "<ctrl>+<shift>+<space>"


@pytest.mark.parametrize(
    "toml_body",
    [
        "[audio]\nsample_rate = 44100\n",
        "[audio]\nframe_samples = 256\n",
        "[audio]\nendpoint_silence_ms = 500\n",
        "[audio]\nendpoint_silence_ms = 1200\n",
        "[stt]\nbeam_size = 0\n",
        "[logging]\nlevel = 'VERBOSE'\n",
    ],
)
def test_load_config_rejects_invalid_values(tmp_path: Path, toml_body: str) -> None:
    cfg_file = tmp_path / "bad.toml"
    cfg_file.write_text(toml_body, encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(cfg_file)


def test_state_manager_notifies_only_on_change() -> None:
    mgr = StateManager(AppState.LISTENING)
    seen: list[AppState] = []
    mgr.subscribe(seen.append)

    mgr.set(AppState.LISTENING)
    assert seen == []

    mgr.set(AppState.PROCESSING)
    mgr.set(AppState.PAUSED_HARD)
    assert seen == [AppState.PROCESSING, AppState.PAUSED_HARD]
    assert mgr.get() == AppState.PAUSED_HARD
