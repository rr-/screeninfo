"""Monitors from AppKit's NSScreen on macOS."""

from collections.abc import Iterable, Sequence

from screeninfo.common import Monitor


# https://developer.apple.com/documentation/appkit/nsscreen/1388371-main
# first entry in array is always the primary screen
def check_primary(screens: Sequence[object], screen: object) -> bool:
    """Tell whether screen is the primary one, the first in screens."""
    return screen == screens[0]


def size_in_mm(
    width: float, height: float
) -> tuple[int, int] | tuple[None, None]:
    """Round a size in millimetres, or give None where it is unknown.

    Quartz reports a size of zero for displays that tell nothing about
    their physical size.
    """
    if not width or not height:
        return None, None
    return round(width), round(height)


def enumerate_monitors() -> Iterable[Monitor]:
    """List the monitors that NSScreen reports."""
    # pyobjc, installed on macOS only.
    from AppKit import (  # noqa: PLC0415  # ty: ignore[import-not-found]
        NSScreen,
    )
    from Quartz import (  # noqa: PLC0415  # ty: ignore[import-not-found]
        CGDisplayScreenSize,
    )

    screens = NSScreen.screens()

    for screen in screens:
        f = screen.frame
        if callable(f):
            f = f()

        display_id = int(screen.deviceDescription()["NSScreenNumber"])
        size = CGDisplayScreenSize(display_id)
        width_mm, height_mm = size_in_mm(size.width, size.height)

        yield Monitor(
            x=int(f.origin.x),
            y=int(f.origin.y),
            width=int(f.size.width),
            height=int(f.size.height),
            width_mm=width_mm,
            height_mm=height_mm,
            is_primary=check_primary(screens, screen),
            name=screen.localizedName(),
        )
