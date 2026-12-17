import sys
from types import SimpleNamespace

import pytest

from screeninfo import Monitor
from screeninfo.enumerators import osx


def make_screen(
    rect: tuple[float, float, float, float], name: str, number: int = 1
) -> SimpleNamespace:
    """Build a stand-in for an NSScreen, whose frame is a method."""
    x, y, width, height = rect
    frame = SimpleNamespace(
        origin=SimpleNamespace(x=x, y=y),
        size=SimpleNamespace(width=width, height=height),
    )
    return SimpleNamespace(
        frame=lambda: frame,
        localizedName=lambda: name,
        deviceDescription=lambda: {"NSScreenNumber": number},
    )


@pytest.fixture
def screens(monkeypatch: pytest.MonkeyPatch) -> list[SimpleNamespace]:
    """Install a fake AppKit and Quartz that report the returned screens."""
    items: list[SimpleNamespace] = []
    sizes = {1: (527.0, 297.4), 2: (0.0, 0.0)}

    def display_screen_size(display_id: int) -> SimpleNamespace:
        width, height = sizes[display_id]
        return SimpleNamespace(width=width, height=height)

    quartz = SimpleNamespace(CGDisplayScreenSize=display_screen_size)
    monkeypatch.setitem(sys.modules, "Quartz", quartz)
    appkit = SimpleNamespace(NSScreen=SimpleNamespace(screens=lambda: items))
    monkeypatch.setitem(sys.modules, "AppKit", appkit)
    return items


def test_enumerate_monitors_reports_the_localized_name(
    screens: list[SimpleNamespace],
) -> None:
    screens.append(make_screen((0, 0, 1920, 1080), "Built-in Retina Display"))
    assert list(osx.enumerate_monitors()) == [
        Monitor(
            x=0,
            y=0,
            width=1920,
            height=1080,
            width_mm=527,
            height_mm=297,
            name="Built-in Retina Display",
            is_primary=True,
        )
    ]


def test_enumerate_monitors_leaves_an_unknown_size_empty(
    screens: list[SimpleNamespace],
) -> None:
    screens.append(make_screen((0, 0, 1920, 1080), "Projector", number=2))
    (monitor,) = osx.enumerate_monitors()
    assert (monitor.width_mm, monitor.height_mm) == (None, None)


def test_enumerate_monitors_counts_y_down_from_the_primary_top(
    screens: list[SimpleNamespace],
) -> None:
    # AppKit: the primary sits at y=0, a monitor above it at y=1080 and
    # one below it at y=-720.
    screens.append(make_screen((0, 0, 1920, 1080), "Primary"))
    screens.append(make_screen((0, 1080, 1920, 1080), "Above"))
    screens.append(make_screen((0, -720, 1280, 720), "Below"))
    assert [(m.name, m.y) for m in osx.enumerate_monitors()] == [
        ("Primary", 0),
        ("Above", -1080),
        ("Below", 1080),
    ]


def test_enumerate_monitors_without_screens(
    screens: list[SimpleNamespace],
) -> None:
    assert not screens
    assert list(osx.enumerate_monitors()) == []
