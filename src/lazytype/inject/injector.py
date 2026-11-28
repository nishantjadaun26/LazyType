"""Text injection via clipboard paste."""

from __future__ import annotations

import logging
import time
from typing import Protocol

from lazytype.inject.clipboard import ClipboardBackend

logger = logging.getLogger(__name__)


class KeySender(Protocol):
    """Interface for sending paste keystrokes."""

    def send_paste(self) -> None:
        """Send Ctrl+V to the focused window."""
        ...


class PynputKeySender:
    """Sends Ctrl+V using pynput.keyboard.Controller."""

    def __init__(self) -> None:
        from pynput.keyboard import Controller

        self._controller = Controller()

    def send_paste(self) -> None:
        from pynput.keyboard import Key

        with self._controller.pressed(Key.ctrl):
            self._controller.press("v")
            self._controller.release("v")


class ClipboardInjector:
    """Injects text into the focused window by saving, pasting, and restoring the clipboard."""

    def __init__(
        self,
        clipboard: ClipboardBackend,
        key_sender: KeySender,
        *,
        paste_delay_ms: int = 120,
    ) -> None:
        self._clipboard = clipboard
        self._key_sender = key_sender
        self._paste_delay_s = paste_delay_ms / 1000.0

    def inject(self, text: str) -> None:
        """Inject text into the currently focused window."""
        if not text:
            return
        saved = ""
        try:
            saved = self._clipboard.get_text()
        except Exception as exc:
            logger.warning("Failed to read clipboard before paste: %s", exc)

        try:
            self._clipboard.set_text(text)
            self._key_sender.send_paste()
            if self._paste_delay_s > 0:
                time.sleep(self._paste_delay_s)
        finally:
            try:
                self._clipboard.set_text(saved)
            except Exception as exc:
                logger.warning("Failed to restore clipboard after paste: %s", exc)
