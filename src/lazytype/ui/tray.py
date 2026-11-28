"""System tray icon using pystray and Pillow."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from lazytype.state import AppState

logger = logging.getLogger(__name__)

STATE_COLORS: dict[AppState, str] = {
    AppState.LISTENING: "#22c55e",
    AppState.PROCESSING: "#f59e0b",
    AppState.PAUSED_HARD: "#6b7280",
    AppState.PAUSED_VOICE: "#3b82f6",
    AppState.ERROR: "#ef4444",
}

STATE_LABELS: dict[AppState, str] = {
    AppState.LISTENING: "LazyType: Listening",
    AppState.PROCESSING: "LazyType: Processing",
    AppState.PAUSED_HARD: "LazyType: Paused (mic off)",
    AppState.PAUSED_VOICE: "LazyType: Paused (voice)",
    AppState.ERROR: "LazyType: Error",
}


def _create_icon_image(color: str) -> Any:
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((8, 8, 56, 56), fill=color)
    return img


class TrayController:
    """Manages the Windows system tray icon and context menu."""

    def __init__(
        self,
        *,
        on_toggle_pause: Callable[[], None],
        on_quit: Callable[[], None],
        initial_state: AppState = AppState.LISTENING,
    ) -> None:
        self._on_toggle_pause = on_toggle_pause
        self._on_quit = on_quit
        self._state = initial_state
        self._icon: Any = None

    def set_state(self, state: AppState) -> None:
        """Update the tray icon color and tooltip for the given state."""
        self._state = state
        if self._icon is not None:
            self._icon.icon = _create_icon_image(STATE_COLORS[state])
            self._icon.title = STATE_LABELS[state]

    def run(self) -> None:
        """Start the tray icon event loop (blocking until stop() is called)."""
        import pystray

        menu = pystray.Menu(
            pystray.MenuItem("Toggle Pause", lambda _icon, _item: self._on_toggle_pause()),
            pystray.MenuItem("Quit", lambda _icon, _item: self._on_quit()),
        )
        self._icon = pystray.Icon(
            "LazyType",
            _create_icon_image(STATE_COLORS[self._state]),
            STATE_LABELS[self._state],
            menu=menu,
        )
        logger.info("System tray icon started")
        self._icon.run()

    def stop(self) -> None:
        """Stop and remove the tray icon."""
        if self._icon is not None:
            self._icon.stop()
            self._icon = None
        logger.info("System tray icon stopped")
