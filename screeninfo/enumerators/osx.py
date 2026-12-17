"""Monitors from AppKit's NSScreen on macOS."""

from collections.abc import Iterable, Sequence

from screeninfo.common import Monitor


# https://developer.apple.com/documentation/appkit/nsscreen/1388371-main
# first entry in array is always the primary screen
def check_primary(screens: Sequence[object], screen: object) -> bool:
    """Tell whether screen is the primary one, the first in screens."""
    return screen == screens[0]


def enumerate_monitors() -> Iterable[Monitor]:
    """List the monitors that NSScreen reports."""
    # pyobjc, installed on macOS only.
    from AppKit import (  # noqa: PLC0415  # ty: ignore[import-not-found]
        NSScreen,
    )

    screens = NSScreen.screens()

    for screen in screens:
        f = screen.frame
        if callable(f):
            f = f()

        yield Monitor(
            x=int(f.origin.x),
            y=int(f.origin.y),
            width=int(f.size.width),
            height=int(f.size.height),
            is_primary=check_primary(screens, screen),
            name=screen.localizedName(),
        )
