"""One module per way of listing monitors, each with enumerate_monitors()."""

from screeninfo.enumerators import (
    cygwin,
    drm,
    osx,
    windows,
    xinerama,
    xrandr,
)

__all__ = ["cygwin", "drm", "osx", "windows", "xinerama", "xrandr"]
