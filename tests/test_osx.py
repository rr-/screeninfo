import sys
from types import SimpleNamespace

import pytest

from screeninfo import Monitor
from screeninfo.enumerators import osx


def make_screen(
    x: float, y: float, width: float, height: float, name: str
) -> SimpleNamespace:
    """Build a stand-in for an NSScreen, whose frame is a method."""
    frame = SimpleNamespace(
        origin=SimpleNamespace(x=x, y=y),
        size=SimpleNamespace(width=width, height=height),
    )
    return SimpleNamespace(frame=lambda: frame, localizedName=lambda: name)


@pytest.fixture
def screens(monkeypatch: pytest.MonkeyPatch) -> list[SimpleNamespace]:
    """Install a fake AppKit that reports the returned list of screens."""
    items: list[SimpleNamespace] = []
    appkit = SimpleNamespace(NSScreen=SimpleNamespace(screens=lambda: items))
    monkeypatch.setitem(sys.modules, "AppKit", appkit)
    return items


def test_enumerate_monitors_reports_the_localized_name(
    screens: list[SimpleNamespace],
) -> None:
    screens.append(make_screen(0, 0, 1920, 1080, "Built-in Retina Display"))
    assert list(osx.enumerate_monitors()) == [
        Monitor(
            x=0,
            y=0,
            width=1920,
            height=1080,
            name="Built-in Retina Display",
            is_primary=True,
        )
    ]
