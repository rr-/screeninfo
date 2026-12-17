"""Monitors from the Win32 API on Windows."""

from __future__ import annotations

import contextlib
import ctypes
from typing import TYPE_CHECKING

from screeninfo.common import Monitor
from screeninfo.enumerators import _displayconfig

if TYPE_CHECKING:
    from collections.abc import Generator, Iterable

CCHDEVICENAME = 32
# gdi32.GetDeviceCaps indexes of the monitor size in millimetres
HORZSIZE = 4
VERTSIZE = 6
PROCESS_PER_MONITOR_DPI_AWARE = 2
ENUM_CURRENT_SETTINGS = -1
# DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2, a pseudo handle
DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4


def _set_process_dpi_aware() -> None:
    """Make the whole process DPI aware, on Windows before 10 (1607).

    Those versions have no per-thread awareness, so this is the only way
    to get physical pixels. It stays in effect for the process.
    """
    try:
        shcore = ctypes.WinDLL("shcore")
        shcore.SetProcessDpiAwareness.argtypes = [ctypes.c_int]
        # An HRESULT, read as a plain long: E_ACCESSDENIED only says that
        # the awareness is already set, which every call after the first
        # one gets.
        shcore.SetProcessDpiAwareness.restype = ctypes.c_long
        shcore.SetProcessDpiAwareness(PROCESS_PER_MONITOR_DPI_AWARE)
    except (OSError, AttributeError):
        # No shcore (Windows 7): the unaware sizes are all there is.
        pass


@contextlib.contextmanager
def _dpi_aware(user32: ctypes.WinDLL) -> Generator[None]:
    """Be DPI aware in the block, so that sizes are physical pixels.

    Windows reports virtualized sizes to DPI unaware programs. Only the
    calling thread is changed, and only for the block: making the whole
    process aware cannot be undone and breaks the scaling of GUI
    toolkits in the host program (#74, #87).
    """
    try:
        set_context = user32.SetThreadDpiAwarenessContext
    except AttributeError:
        # Before Windows 10 version 1607.
        _set_process_dpi_aware()
        yield
        return

    set_context.argtypes = [ctypes.c_void_p]
    # The previous context, NULL when the call fails.
    set_context.restype = ctypes.c_void_p
    previous = set_context(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)
    try:
        yield
    finally:
        if previous:
            set_context(previous)


def enumerate_monitors() -> Iterable[Monitor]:  # noqa: PLR0915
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

    class DEVMODEW(ctypes.Structure):
        _fields_ = [
            ("dmDeviceName", wintypes.WCHAR * CCHDEVICENAME),
            ("dmSpecVersion", wintypes.WORD),
            ("dmDriverVersion", wintypes.WORD),
            ("dmSize", wintypes.WORD),
            ("dmDriverExtra", wintypes.WORD),
            ("dmFields", wintypes.DWORD),
            # The union of the printer fields and the display ones
            # (position, orientation), which are not used here.
            ("dmUnion", ctypes.c_ubyte * 16),
            ("dmColor", ctypes.c_short),
            ("dmDuplex", ctypes.c_short),
            ("dmYResolution", ctypes.c_short),
            ("dmTTOption", ctypes.c_short),
            ("dmCollate", ctypes.c_short),
            ("dmFormName", wintypes.WCHAR * 32),
            ("dmLogPixels", wintypes.WORD),
            ("dmBitsPerPel", wintypes.DWORD),
            ("dmPelsWidth", wintypes.DWORD),
            ("dmPelsHeight", wintypes.DWORD),
            ("dmDisplayFlags", wintypes.DWORD),
            ("dmDisplayFrequency", wintypes.DWORD),
            ("dmICMMethod", wintypes.DWORD),
            ("dmICMIntent", wintypes.DWORD),
            ("dmMediaType", wintypes.DWORD),
            ("dmDitherType", wintypes.DWORD),
            ("dmReserved1", wintypes.DWORD),
            ("dmReserved2", wintypes.DWORD),
            ("dmPanningWidth", wintypes.DWORD),
            ("dmPanningHeight", wintypes.DWORD),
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

    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.ReleaseDC.restype = ctypes.c_int
    user32.GetMonitorInfoW.argtypes = [
        wintypes.HMONITOR,
        ctypes.POINTER(MONITORINFOEXW),
    ]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    user32.EnumDisplaySettingsW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        ctypes.POINTER(DEVMODEW),
    ]
    user32.EnumDisplaySettingsW.restype = wintypes.BOOL
    user32.EnumDisplayMonitors.argtypes = [
        wintypes.HDC,
        wintypes.LPRECT,
        MonitorEnumProc,
        wintypes.LPARAM,
    ]
    user32.EnumDisplayMonitors.restype = wintypes.BOOL
    gdi32.GetDeviceCaps.argtypes = [wintypes.HDC, ctypes.c_int]
    gdi32.GetDeviceCaps.restype = ctypes.c_int
    models = _displayconfig.get_models()
    monitors = []

    def check_primary(rct: wintypes.RECT) -> bool:
        return rct.left == 0 and rct.top == 0

    def get_refresh_rate(name: str | None) -> float | None:
        if name is None:
            return None
        mode = DEVMODEW()
        mode.dmSize = ctypes.sizeof(DEVMODEW)
        if not user32.EnumDisplaySettingsW(
            name, ENUM_CURRENT_SETTINGS, ctypes.byref(mode)
        ):
            return None
        # 0 and 1 stand for the default rate of the hardware. The rate is
        # a whole number of Hz: 59.94 is reported as 59 or 60.
        if mode.dmDisplayFrequency <= 1:
            return None
        return float(mode.dmDisplayFrequency)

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
                model=models.get(name),
                refresh_rate=get_refresh_rate(name),
            )
        )
        return True

    # A device context of the whole virtual desktop: EnumDisplayMonitors
    # then passes the callback one context for each monitor, which gives
    # its physical size. When GetDC fails it returns None, and monitors
    # are listed without physical sizes.
    with _dpi_aware(user32):
        dc_full = user32.GetDC(None)
        try:
            user32.EnumDisplayMonitors(
                dc_full, None, MonitorEnumProc(callback), 0
            )
        finally:
            if dc_full:
                user32.ReleaseDC(None, dc_full)

    yield from monitors
