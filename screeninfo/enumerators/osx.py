"""Monitors from AppKit's NSScreen on macOS."""

from collections.abc import Iterable, Sequence
from typing import Any

from screeninfo.common import Monitor


# https://developer.apple.com/documentation/appkit/nsscreen/1388371-main
# first entry in array is always the primary screen
def check_primary(screens: Sequence[object], screen: object) -> bool:
    """Tell whether screen is the primary one, the first in screens."""
    return screen == screens[0]


def frame_of(screen: Any) -> Any:  # noqa: ANN401
    """Get the frame of an NSScreen, a property or a method in pyobjc."""
    frame = screen.frame
    return frame() if callable(frame) else frame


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


def top_left_y(y: float, height: float, primary_height: float) -> float:
    """Turn an AppKit y into one that grows downwards from the primary top.

    AppKit puts the origin at the bottom left of the primary screen and
    counts y upwards, and y is where a screen's bottom edge is. Every
    other enumerator gives the y of the top edge, counted downwards from
    the top of the primary screen.
    """
    return primary_height - (y + height)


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

    if not screens:
        return

    primary_height = frame_of(screens[0]).size.height

    for screen in screens:
        f = frame_of(screen)

        display_id = int(screen.deviceDescription()["NSScreenNumber"])
        size = CGDisplayScreenSize(display_id)
        width_mm, height_mm = size_in_mm(size.width, size.height)

        yield Monitor(
            x=int(f.origin.x),
            y=int(top_left_y(f.origin.y, f.size.height, primary_height)),
            width=int(f.size.width),
            height=int(f.size.height),
            width_mm=width_mm,
            height_mm=height_mm,
            is_primary=check_primary(screens, screen),
            name=screen.localizedName(),
        )
