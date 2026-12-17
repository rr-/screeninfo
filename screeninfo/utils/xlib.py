"""Access to Xlib for the enumerators that query an X server.

Xlib and its extensions keep state shared between display connections,
and calls from several threads at once corrupt the heap (#92), so every
connection is opened through open_display(), which holds one lock until
it closes the display.
"""

from __future__ import annotations

import contextlib
import ctypes
import threading
from typing import TYPE_CHECKING

from screeninfo.common import ScreenInfoError
from screeninfo.utils.library import load_library

if TYPE_CHECKING:
    from collections.abc import Generator

_LOCK = threading.Lock()


@contextlib.contextmanager
def open_display() -> Generator[
    tuple[ctypes.CDLL, ctypes._Pointer[ctypes.c_void_p]]
]:
    """Open the default display, holding the Xlib lock until it closes.

    Yields the X11 library and the display.
    """
    with _LOCK:
        xlib = load_library("X11")
        xlib.XOpenDisplay.argtypes = [ctypes.c_char_p]
        xlib.XOpenDisplay.restype = ctypes.POINTER(ctypes.c_void_p)
        xlib.XCloseDisplay.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
        xlib.XCloseDisplay.restype = ctypes.c_int

        display = xlib.XOpenDisplay(b"")
        if not display:
            msg = "Could not open display"
            raise ScreenInfoError(msg)
        try:
            yield xlib, display
        finally:
            xlib.XCloseDisplay(display)
