"""Monitors from user32.dll, through Cygwin's C ABI."""

from __future__ import annotations

import ctypes
from typing import TYPE_CHECKING

from screeninfo.common import Monitor

if TYPE_CHECKING:
    from collections.abc import Iterable

# The Win32 types, spelled as in C.
LONG = ctypes.c_int32
BOOL = ctypes.c_int
HANDLE = ctypes.c_void_p
HMONITOR = HANDLE
HDC = HANDLE
LPARAM = ctypes.c_ssize_t  # LONG_PTR, signed and pointer-sized


class RECT(ctypes.Structure):
    """The Win32 RECT: a rectangle by its edges."""

    _fields_ = [
        ("left", LONG),
        ("top", LONG),
        ("right", LONG),
        ("bottom", LONG),
    ]


MonitorEnumProc = ctypes.CFUNCTYPE(
    BOOL, HMONITOR, HDC, ctypes.POINTER(RECT), LPARAM
)


def enumerate_monitors() -> Iterable[Monitor]:
    """List the monitors that user32.dll reports."""
    user32 = ctypes.cdll.LoadLibrary("user32.dll")

    user32.EnumDisplayMonitors.argtypes = [
        HANDLE,
        ctypes.POINTER(RECT),
        MonitorEnumProc,
        LPARAM,
    ]
    user32.EnumDisplayMonitors.restype = ctypes.c_bool

    monitors = []

    def check_primary(rct: RECT) -> bool:
        return rct.left == 0 and rct.top == 0

    def callback(
        monitor: int | None,
        dc: int | None,
        rect: ctypes._Pointer[RECT],
        data: int,
    ) -> int:
        rct = rect.contents
        monitors.append(
            Monitor(
                x=rct.left,
                y=rct.top,
                width=rct.right - rct.left,
                height=rct.bottom - rct.top,
                is_primary=check_primary(rct),
            )
        )
        return 1

    user32.EnumDisplayMonitors(None, None, MonitorEnumProc(callback), 0)

    yield from monitors
