"""Monitors from the Win32 API on Windows."""

from __future__ import annotations

import ctypes
from typing import TYPE_CHECKING

from screeninfo.common import Monitor

if TYPE_CHECKING:
    from collections.abc import Iterable

CCHDEVICENAME = 32
# gdi32.GetDeviceCaps indexes of the monitor size in millimetres
HORZSIZE = 4
VERTSIZE = 6
PROCESS_PER_MONITOR_DPI_AWARE = 2


def enumerate_monitors() -> Iterable[Monitor]:
    """List the monitors that the Win32 API reports."""
    # Windows only: every enumerator module is imported on every platform,
    # and ctypes.wintypes fails to import outside Windows on older Pythons.
    from ctypes import wintypes  # noqa: PLC0415

    class MONITORINFOEXW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", wintypes.RECT),
            ("rcWork", wintypes.RECT),
            ("dwFlags", wintypes.DWORD),
            ("szDevice", wintypes.WCHAR * CCHDEVICENAME),
        ]

    # A C type name; WINFUNCTYPE exists only on Windows.
    MonitorEnumProc = ctypes.WINFUNCTYPE(  # noqa: N806
        wintypes.BOOL,
        wintypes.HMONITOR,
        wintypes.HDC,
        wintypes.LPRECT,
        wintypes.LPARAM,
    )

    # Own library instances, so that the signatures set here do not change
    # ctypes.windll for other code in the process. Without them, ctypes
    # passes and returns every handle as a 32-bit int, which cuts 64-bit
    # handles.
    user32 = ctypes.WinDLL("user32")
    gdi32 = ctypes.WinDLL("gdi32")
    shcore = ctypes.WinDLL("shcore")

    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.ReleaseDC.restype = ctypes.c_int
    user32.GetMonitorInfoW.argtypes = [
        wintypes.HMONITOR,
        ctypes.POINTER(MONITORINFOEXW),
    ]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    user32.EnumDisplayMonitors.argtypes = [
        wintypes.HDC,
        wintypes.LPRECT,
        MonitorEnumProc,
        wintypes.LPARAM,
    ]
    user32.EnumDisplayMonitors.restype = wintypes.BOOL
    gdi32.GetDeviceCaps.argtypes = [wintypes.HDC, ctypes.c_int]
    gdi32.GetDeviceCaps.restype = ctypes.c_int
    shcore.SetProcessDpiAwareness.argtypes = [ctypes.c_int]
    # An HRESULT, read as a plain long: E_ACCESSDENIED only says that the
    # awareness is already set, which every call after the first one gets.
    shcore.SetProcessDpiAwareness.restype = ctypes.c_long

    monitors = []

    def check_primary(rct: wintypes.RECT) -> bool:
        return rct.left == 0 and rct.top == 0

    def callback(
        monitor: int | None,
        dc: int | None,
        rect: ctypes._Pointer[wintypes.RECT],
        data: int,
    ) -> bool:
        info = MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(MONITORINFOEXW)
        if user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            name = info.szDevice
        else:
            name = None

        # Without a device context there is no physical size.
        if dc:
            width_mm = gdi32.GetDeviceCaps(dc, HORZSIZE)
            height_mm = gdi32.GetDeviceCaps(dc, VERTSIZE)
        else:
            width_mm = None
            height_mm = None

        rct = rect.contents
        monitors.append(
            Monitor(
                x=rct.left,
                y=rct.top,
                width=rct.right - rct.left,
                height=rct.bottom - rct.top,
                width_mm=width_mm,
                height_mm=height_mm,
                name=name,
                is_primary=check_primary(rct),
            )
        )
        return True

    # Make the process DPI aware so it will detect the actual
    # resolution and not a virtualized resolution reported by
    # Windows when DPI virtualization is in use.
    #
    # benshep 2020-03-31: this gives the correct behaviour on Windows 10 when
    # multiple monitors have different DPIs.
    shcore.SetProcessDpiAwareness(PROCESS_PER_MONITOR_DPI_AWARE)

    # A device context of the whole virtual desktop: EnumDisplayMonitors
    # then passes the callback one context for each monitor, which gives
    # its physical size. When GetDC fails it returns None, and monitors
    # are listed without physical sizes.
    dc_full = user32.GetDC(None)
    try:
        user32.EnumDisplayMonitors(dc_full, None, MonitorEnumProc(callback), 0)
    finally:
        if dc_full:
            user32.ReleaseDC(None, dc_full)

    yield from monitors
