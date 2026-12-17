"""The screen of the browser, for Python running under Emscripten.

That is Pyodide and pygbag. Python can see the one screen that
``window.screen`` describes, not the several that a desktop has.
"""

import platform
import sys
from collections.abc import Iterable

from screeninfo.common import Monitor, ScreenInfoError


def get_window() -> object:
    """Get the JavaScript window: ``js`` in Pyodide, else pygbag's."""
    if sys.platform != "emscripten":
        msg = "not running under Emscripten"
        raise ScreenInfoError(msg)
    try:
        # Exists only under Emscripten, and only in Pyodide.
        import js  # noqa: PLC0415  # ty: ignore[import-not-found]
    except ImportError:
        return platform.window  # ty: ignore[missing-attribute]
    return js


def monitor_from_window(window: object) -> Monitor:
    """Describe window.screen, in device pixels.

    The screen and its available position are in CSS pixels, so they
    are scaled by the device pixel ratio. The position is that of the
    available area where the browser tells it (availLeft and availTop
    are not standard) and 0 elsewhere.
    """
    screen = window.screen  # ty: ignore[missing-attribute]
    ratio = getattr(window, "devicePixelRatio", None) or 1

    def scaled(value: float | None) -> int:
        return round((value or 0) * ratio)

    return Monitor(
        x=scaled(getattr(screen, "availLeft", None)),
        y=scaled(getattr(screen, "availTop", None)),
        width=scaled(screen.width),
        height=scaled(screen.height),
        is_primary=True,
    )


def enumerate_monitors() -> Iterable[Monitor]:
    """List the one screen of the browser."""
    yield monitor_from_window(get_window())
