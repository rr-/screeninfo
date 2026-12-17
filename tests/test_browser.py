import sys
from types import SimpleNamespace

import pytest

from screeninfo import Monitor, ScreenInfoError
from screeninfo.enumerators import browser


def make_window(**screen: float) -> SimpleNamespace:
    """Build a stand-in for window, with a screen of the given fields."""
    return SimpleNamespace(
        devicePixelRatio=2, screen=SimpleNamespace(**screen)
    )


def test_monitor_is_scaled_by_the_device_pixel_ratio() -> None:
    window = make_window(width=1440, height=900)
    assert browser.monitor_from_window(window) == Monitor(
        x=0, y=0, width=2880, height=1800, is_primary=True
    )


def test_monitor_takes_the_available_position() -> None:
    window = make_window(width=1920, height=1080, availLeft=-1920, availTop=24)
    monitor = browser.monitor_from_window(window)
    assert (monitor.x, monitor.y) == (-3840, 48)


def test_monitor_without_a_device_pixel_ratio() -> None:
    window = SimpleNamespace(screen=SimpleNamespace(width=800, height=600))
    monitor = browser.monitor_from_window(window)
    assert (monitor.width, monitor.height) == (800, 600)


def test_get_window_refuses_other_platforms(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(ScreenInfoError, match="Emscripten"):
        browser.get_window()


def test_get_window_prefers_pyodide_js(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_js = SimpleNamespace(
        devicePixelRatio=1, screen=SimpleNamespace(width=10, height=20)
    )
    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.setitem(sys.modules, "js", fake_js)
    assert browser.get_window() is fake_js
    assert list(browser.enumerate_monitors()) == [
        Monitor(x=0, y=0, width=10, height=20, is_primary=True)
    ]


def test_get_window_falls_back_to_pygbag_platform_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window = make_window(width=1, height=2)
    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.setitem(sys.modules, "js", None)  # makes import js fail
    monkeypatch.setattr(browser.platform, "window", window, raising=False)
    assert browser.get_window() is window
