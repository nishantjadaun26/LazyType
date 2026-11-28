"""Global hotkey listener using pynput."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)


class HotkeyListener:
    """Listens for a global hotkey combination and invokes a callback."""

    def __init__(self, hotkey: str, on_toggle: Callable[[], None]) -> None:
        self._hotkey = hotkey
        self._on_toggle = on_toggle
        self._listener: Any = None

    def start(self) -> None:
        """Start the global hotkey listener thread."""
        if self._listener is not None:
            return
        from pynput.keyboard import GlobalHotKeys

        self._listener = GlobalHotKeys({self._hotkey: self._on_toggle})
        self._listener.start()
        logger.info("Global hotkey listener started (%s)", self._hotkey)

    def stop(self) -> None:
        """Stop the global hotkey listener."""
        if self._listener is None:
            return
        try:
            self._listener.stop()
        finally:
            self._listener = None
        logger.info("Global hotkey listener stopped")
