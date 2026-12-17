import ctypes
from collections.abc import Iterable
from typing import Any

from screeninfo.common import Monitor

# The Win32 types, spelled as in C.
LONG = ctypes.c_int32
BOOL = ctypes.c_int
HANDLE = ctypes.c_void_p
HMONITOR = HANDLE
HDC = HANDLE
LPARAM = ctypes.c_ssize_t  # LONG_PTR, signed and pointer-sized


class RECT(ctypes.Structure):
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
    user32 = ctypes.cdll.LoadLibrary("user32.dll")

    user32.EnumDisplayMonitors.argtypes = [
        HANDLE,
        ctypes.POINTER(RECT),
        MonitorEnumProc,
        LPARAM,
    ]
    user32.EnumDisplayMonitors.restype = ctypes.c_bool

    monitors = []

    def check_primary(rct: Any) -> bool:
        return rct.left == 0 and rct.top == 0

    def callback(monitor: Any, dc: Any, rect: Any, data: Any) -> int:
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
