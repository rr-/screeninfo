"""Monitors from the Xinerama extension of an X server."""

import ctypes
from collections.abc import Iterable

from screeninfo.common import Monitor, ScreenInfoError
from screeninfo.utils.library import load_library
from screeninfo.utils.xlib import open_display


def enumerate_monitors() -> Iterable[Monitor]:
    """List the monitors that Xinerama reports."""
    # List under the Xlib lock, yield after releasing it.
    monitors = list(_enumerate_monitors())
    yield from monitors


def _enumerate_monitors() -> Iterable[Monitor]:
    class XineramaScreenInfo(ctypes.Structure):
        _fields_ = [
            ("screen_number", ctypes.c_int),
            ("x", ctypes.c_short),
            ("y", ctypes.c_short),
            ("width", ctypes.c_short),
            ("height", ctypes.c_short),
        ]

    xinerama = load_library("Xinerama")

    with open_display() as (xlib, display):
        xlib.XFree.argtypes = [ctypes.c_void_p]
        xlib.XFree.restype = None

        if not xinerama.XineramaIsActive(display):
            msg = "Xinerama is not active"
            raise ScreenInfoError(msg)

        number = ctypes.c_int()
        xinerama.XineramaQueryScreens.restype = ctypes.POINTER(
            XineramaScreenInfo
        )
        infos = xinerama.XineramaQueryScreens(display, ctypes.byref(number))
        infos = ctypes.cast(
            infos, ctypes.POINTER(XineramaScreenInfo * number.value)
        ).contents

        for info in infos:
            yield Monitor(
                x=info.x, y=info.y, width=info.width, height=info.height
            )

        xlib.XFree(infos)
