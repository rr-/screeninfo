"""One module per way of listing monitors, each with enumerate_monitors()."""

from screeninfo.enumerators import (
    browser,
    cygwin,
    drm,
    osx,
    windows,
    wsl,
    xinerama,
    xrandr,
)

__all__ = [
    "browser",
    "cygwin",
    "drm",
    "osx",
    "windows",
    "wsl",
    "xinerama",
    "xrandr",
]
