"""The types that the public API returns and takes."""

import enum
import math
from dataclasses import dataclass

MM_PER_INCH = 25.4


@dataclass
class Monitor:
    """Stores the resolution and position of a monitor.

    An inactive monitor is connected but not lit: it has no position or
    size, so those are 0. It is listed only on request, see
    :func:`get_monitors`.
    """

    x: int
    y: int
    width: int
    height: int
    width_mm: int | None = None
    height_mm: int | None = None
    name: str | None = None
    is_primary: bool | None = None
    model: str | None = None
    refresh_rate: float | None = None
    is_active: bool = True

    @property
    def diagonal_inches(self) -> float | None:
        """The diagonal of the screen in inches, from its physical size.

        None when the system reports no physical size, or a size of zero,
        as it does for some projectors.
        """
        if not self.width_mm or not self.height_mm:
            return None
        return math.hypot(self.width_mm, self.height_mm) / MM_PER_INCH

    def __repr__(self) -> str:
        """Show every field, the name quoted."""
        return (
            f"Monitor("
            f"x={self.x}, y={self.y}, "
            f"width={self.width}, height={self.height}, "
            f"width_mm={self.width_mm}, height_mm={self.height_mm}, "
            f"name={self.name!r}, "
            f"is_primary={self.is_primary}, "
            f"model={self.model!r}, "
            f"refresh_rate={self.refresh_rate}, "
            f"is_active={self.is_active}"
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
    WSL = "wsl"
    Browser = "browser"
