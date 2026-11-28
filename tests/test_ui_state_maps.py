"""Unit tests for UI tray state mappings."""

from __future__ import annotations

from lazytype.state import AppState
from lazytype.ui.tray import STATE_COLORS, STATE_LABELS


def test_all_app_states_have_tray_color_and_label() -> None:
    for state in AppState:
        assert state in STATE_COLORS
        assert state in STATE_LABELS
        assert STATE_COLORS[state].startswith("#")
        assert STATE_LABELS[state].startswith("LazyType:")
