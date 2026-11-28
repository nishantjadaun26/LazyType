"""Smoke tests for package metadata."""

from lazytype import __version__


def test_version_is_defined() -> None:
    """Verify package version string is non-empty."""
    assert isinstance(__version__, str)
    assert len(__version__) > 0
