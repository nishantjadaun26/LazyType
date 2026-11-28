"""Unit tests for ClipboardInjector."""

from __future__ import annotations

from lazytype.inject.injector import ClipboardInjector


class FakeClipboard:
    def __init__(self, initial: str = "original") -> None:
        self.text = initial
        self.history: list[str] = []

    def get_text(self) -> str:
        return self.text

    def set_text(self, text: str) -> None:
        self.text = text
        self.history.append(text)


class FakeKeySender:
    def __init__(self) -> None:
        self.paste_count = 0

    def send_paste(self) -> None:
        self.paste_count += 1


def test_injector_saves_pastes_and_restores_clipboard() -> None:
    cb = FakeClipboard("prior")
    ks = FakeKeySender()
    inj = ClipboardInjector(cb, ks, paste_delay_ms=0)

    inj.inject("hello world")

    assert ks.paste_count == 1
    assert cb.history == ["hello world", "prior"]
    assert cb.text == "prior"


def test_injector_ignores_empty_text() -> None:
    cb = FakeClipboard("prior")
    ks = FakeKeySender()
    inj = ClipboardInjector(cb, ks, paste_delay_ms=0)

    inj.inject("")

    assert ks.paste_count == 0
    assert cb.history == []
