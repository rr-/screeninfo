"""The types that the public API returns and takes."""

import enum
from dataclasses import dataclass


@dataclass
class Monitor:
    """Stores the resolution and position of a monitor."""

    x: int
    y: int
    width: int
    height: int
    width_mm: int | None = None
    height_mm: int | None = None
    name: str | None = None
    is_primary: bool | None = None

    def __repr__(self) -> str:
        """Show every field, the name quoted."""
        return (
            f"Monitor("
            f"x={self.x}, y={self.y}, "
            f"width={self.width}, height={self.height}, "
            f"width_mm={self.width_mm}, height_mm={self.height_mm}, "
            f"name={self.name!r}, "
            f"is_primary={self.is_primary}"
            f")"
        )


class ScreenInfoError(Exception):
    """No enumerator could list the monitors, or one failed."""


class Enumerator(enum.Enum):
    """A way of listing monitors, to force one in get_monitors()."""

    Windows = "windows"
    Cygwin = "cygwin"
    Xrandr = "xrandr"
    Xinerama = "xinerama"
    DRM = "drm"
    OSX = "osx"
