from collections.abc import Iterable
from typing import Any

from screeninfo.common import Monitor


# https://developer.apple.com/documentation/appkit/nsscreen/1388371-main
# first entry in array is always the primary screen
def check_primary(screens: Any, screen: Any) -> bool:
    return screen == screens[0]


def enumerate_monitors() -> Iterable[Monitor]:
    # pyobjc, installed on macOS only.
    from AppKit import NSScreen  # noqa: PLC0415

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
        )
