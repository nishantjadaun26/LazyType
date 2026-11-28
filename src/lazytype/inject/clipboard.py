"""Clipboard abstraction for Phase 1 (pyperclip)."""

from __future__ import annotations

from typing import Protocol


class ClipboardBackend(Protocol):
    """Interface for reading and writing clipboard text."""

    def get_text(self) -> str:
        """Return current clipboard text (or empty string if unavailable)."""
        ...

    def set_text(self, text: str) -> None:
        """Set clipboard text."""
        ...


class PyperclipClipboard:
    """Phase 1 clipboard backend using pyperclip."""

    def get_text(self) -> str:
        import pyperclip

        return str(pyperclip.paste())

    def set_text(self, text: str) -> None:
        import pyperclip

        pyperclip.copy(text)
