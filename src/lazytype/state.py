"""Thread-safe application state management for LazyType."""

from __future__ import annotations

import threading
from collections.abc import Callable
from enum import StrEnum


class AppState(StrEnum):
    """Operational states reflected in the system tray and pipeline."""

    LISTENING = "listening"
    PROCESSING = "processing"
    PAUSED_HARD = "paused_hard"
    PAUSED_VOICE = "paused_voice"
    ERROR = "error"


StateListener = Callable[[AppState], None]


class StateManager:
    """Thread-safe holder for the current AppState with change notifications."""

    def __init__(self, initial: AppState = AppState.LISTENING) -> None:
        self._lock = threading.Lock()
        self._state = initial
        self._listeners: list[StateListener] = []

    def get(self) -> AppState:
        """Return the current application state."""
        with self._lock:
            return self._state

    def set(self, new_state: AppState) -> None:
        """Update the application state and notify listeners if it changed."""
        with self._lock:
            if new_state == self._state:
                return
            self._state = new_state
            listeners = list(self._listeners)
        for listener in listeners:
            listener(new_state)

    def subscribe(self, listener: StateListener) -> None:
        """Register a callback invoked when the state changes."""
        with self._lock:
            self._listeners.append(listener)
