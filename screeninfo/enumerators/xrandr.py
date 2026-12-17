"""Monitors from the RandR extension of an X server."""

import ctypes
import sys
from collections.abc import Iterable

from screeninfo.common import Monitor
from screeninfo.utils.library import load_library
from screeninfo.utils.timing import refresh_rate
from screeninfo.utils.xlib import open_display

RR_CONNECTED = 0
RR_INTERLACE = 0x10
RR_DOUBLE_SCAN = 0x20

# Can list the outputs that are connected but have no CRTC.
SUPPORTS_INACTIVE = True


def enumerate_monitors(*, include_inactive: bool = False) -> Iterable[Monitor]:
    """List the monitors that RandR reports.

    With include_inactive, also the outputs that are connected but have
    no CRTC, as Monitors that are not active.
    """
    # List under the Xlib lock, yield after releasing it.
    monitors = list(_enumerate_monitors(include_inactive=include_inactive))
    yield from monitors


def _enumerate_monitors(*, include_inactive: bool) -> Iterable[Monitor]:
    class XRRCrtcInfo(ctypes.Structure):
        _fields_ = [
            ("timestamp", ctypes.c_ulong),
            ("x", ctypes.c_int),
            ("y", ctypes.c_int),
            ("width", ctypes.c_int),
            ("height", ctypes.c_int),
            ("mode", ctypes.c_long),
            ("rotation", ctypes.c_int),
            ("noutput", ctypes.c_int),
            ("outputs", ctypes.POINTER(ctypes.c_long)),
            ("rotations", ctypes.c_ushort),
            ("npossible", ctypes.c_int),
            ("possible", ctypes.POINTER(ctypes.c_long)),
        ]

    class XRRModeInfo(ctypes.Structure):
        _fields_ = [
            ("id", ctypes.c_ulong),
            ("width", ctypes.c_uint),
            ("height", ctypes.c_uint),
            ("dotClock", ctypes.c_ulong),
            ("hSyncStart", ctypes.c_uint),
            ("hSyncEnd", ctypes.c_uint),
            ("hTotal", ctypes.c_uint),
            ("hSkew", ctypes.c_uint),
            ("vSyncStart", ctypes.c_uint),
            ("vSyncEnd", ctypes.c_uint),
            ("vTotal", ctypes.c_uint),
            ("name", ctypes.c_char_p),
            ("nameLength", ctypes.c_uint),
            ("modeFlags", ctypes.c_ulong),
        ]

    class XRRScreenResources(ctypes.Structure):
        _fields_ = [
            ("timestamp", ctypes.c_ulong),
            ("configTimestamp", ctypes.c_ulong),
            ("ncrtc", ctypes.c_int),
            ("crtcs", ctypes.POINTER(ctypes.c_ulong)),
            ("noutput", ctypes.c_int),
            ("outputs", ctypes.POINTER(ctypes.c_ulong)),
            ("nmode", ctypes.c_int),
            ("modes", ctypes.POINTER(XRRModeInfo)),
        ]

    class XRROutputInfo(ctypes.Structure):
        _fields_ = [
            ("timestamp", ctypes.c_ulong),
            ("crtc", ctypes.c_ulong),
            ("name", ctypes.c_char_p),
            ("nameLen", ctypes.c_int),
            ("mm_width", ctypes.c_ulong),
            ("mm_height", ctypes.c_ulong),
            ("connection", ctypes.c_ushort),
            ("subpixel_order", ctypes.c_ushort),
            ("ncrtc", ctypes.c_int),
            ("crtcs", ctypes.POINTER(ctypes.c_ulong)),
            ("nclone", ctypes.c_int),
            ("clones", ctypes.POINTER(ctypes.c_ulong)),
            ("nmode", ctypes.c_int),
            ("npreferred", ctypes.c_int),
            ("modes", ctypes.POINTER(ctypes.c_ulong)),
        ]

    def check_primary(display_id: int, crtc: XRRCrtcInfo) -> bool:
        return display_id == crtc.contents.outputs.contents.value

    def get_refresh_rate(
        resources: XRRScreenResources, crtc: XRRCrtcInfo
    ) -> float | None:
        # The mode of a CRTC is one of the modes of the resources, by id.
        for i in range(resources.contents.nmode):
            mode = resources.contents.modes[i]
            if mode.id == crtc.contents.mode:
                return refresh_rate(
                    mode.dotClock,
                    mode.hTotal,
                    mode.vTotal,
                    interlaced=bool(mode.modeFlags & RR_INTERLACE),
                    line_repeat=2 if mode.modeFlags & RR_DOUBLE_SCAN else 1,
                )
        return None

    xrandr = load_library("Xrandr")
    xrandr.XRRGetScreenResourcesCurrent.restype = ctypes.POINTER(
        XRRScreenResources
    )
    xrandr.XRRGetOutputInfo.restype = ctypes.POINTER(XRROutputInfo)
    xrandr.XRRGetCrtcInfo.restype = ctypes.POINTER(XRRCrtcInfo)

    with open_display() as (xlib, display):
        root_window = xlib.XDefaultRootWindow(display)
        screen_resources = xrandr.XRRGetScreenResourcesCurrent(
            display, root_window
        )

        for i in range(screen_resources.contents.noutput):
            output_info = xrandr.XRRGetOutputInfo(
                display, screen_resources, screen_resources.contents.outputs[i]
            )

            if output_info.contents.connection != RR_CONNECTED:
                xrandr.XRRFreeOutputInfo(output_info)
                continue

            name = output_info.contents.name.decode(
                sys.getfilesystemencoding()
            )

            if not output_info.contents.crtc:
                try:
                    if include_inactive:
                        yield Monitor(
                            x=0,
                            y=0,
                            width=0,
                            height=0,
                            width_mm=output_info.contents.mm_width,
                            height_mm=output_info.contents.mm_height,
                            name=name,
                            is_primary=False,
                            is_active=False,
                        )
                finally:
                    xrandr.XRRFreeOutputInfo(output_info)
                continue

            try:
                crtc_info = xrandr.XRRGetCrtcInfo(
                    display,
                    screen_resources,
                    output_info.contents.crtc,
                )

                primary_id = xrandr.XRRGetOutputPrimary(display, root_window)

                try:
                    yield Monitor(
                        x=crtc_info.contents.x,
                        y=crtc_info.contents.y,
                        width=crtc_info.contents.width,
                        height=crtc_info.contents.height,
                        width_mm=output_info.contents.mm_width,
                        height_mm=output_info.contents.mm_height,
                        name=name,
                        is_primary=check_primary(primary_id, crtc_info),
                        refresh_rate=get_refresh_rate(
                            screen_resources, crtc_info
                        ),
                    )

                finally:
                    xrandr.XRRFreeCrtcInfo(crtc_info)

            finally:
                xrandr.XRRFreeOutputInfo(output_info)
