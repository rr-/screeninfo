"""Monitor models from the Windows DisplayConfig API."""

from __future__ import annotations

import ctypes

CCHDEVICENAME = 32
QDC_ONLY_ACTIVE_PATHS = 2
ERROR_INSUFFICIENT_BUFFER = 122
DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME = 1
DISPLAYCONFIG_DEVICE_INFO_GET_TARGET_NAME = 2


class LUID(ctypes.Structure):
    """A locally unique identifier, of a graphics adapter."""

    _fields_ = [("LowPart", ctypes.c_uint32), ("HighPart", ctypes.c_int32)]


class DISPLAYCONFIG_PATH_INFO(ctypes.Structure):  # noqa: N801
    """A path from a source to a target; only its ids are read here.

    The source info (20 bytes) and the target info (48 bytes) are
    flattened: the adapter and the id of each come first, the rest is
    padding for the fields that are not used.
    """

    _fields_ = [
        ("sourceAdapterId", LUID),
        ("sourceId", ctypes.c_uint32),
        ("sourceRest", ctypes.c_uint32 * 2),
        ("targetAdapterId", LUID),
        ("targetId", ctypes.c_uint32),
        ("targetRest", ctypes.c_uint32 * 9),
        ("flags", ctypes.c_uint32),
    ]


class DISPLAYCONFIG_MODE_INFO(ctypes.Structure):  # noqa: N801
    """A mode of a path: room for it, as the mode itself is unused."""

    _fields_ = [("data", ctypes.c_uint64 * 8)]


class DISPLAYCONFIG_DEVICE_INFO_HEADER(ctypes.Structure):  # noqa: N801
    """The start of every request to DisplayConfigGetDeviceInfo."""

    _fields_ = [
        ("type", ctypes.c_uint32),
        ("size", ctypes.c_uint32),
        ("adapterId", LUID),
        ("id", ctypes.c_uint32),
    ]


class DISPLAYCONFIG_SOURCE_DEVICE_NAME(ctypes.Structure):  # noqa: N801
    """The GDI device name of a source, as DISPLAY1 with a prefix."""

    _fields_ = [
        ("header", DISPLAYCONFIG_DEVICE_INFO_HEADER),
        ("viewGdiDeviceName", ctypes.c_wchar * CCHDEVICENAME),
    ]


class DISPLAYCONFIG_TARGET_DEVICE_NAME(ctypes.Structure):  # noqa: N801
    """The name of a target, which comes from the monitor's EDID."""

    _fields_ = [
        ("header", DISPLAYCONFIG_DEVICE_INFO_HEADER),
        ("flags", ctypes.c_uint32),
        ("outputTechnology", ctypes.c_uint32),
        ("edidManufactureId", ctypes.c_uint16),
        ("edidProductCodeId", ctypes.c_uint16),
        ("connectorInstance", ctypes.c_uint32),
        ("monitorFriendlyDeviceName", ctypes.c_wchar * 64),
        ("monitorDevicePath", ctypes.c_wchar * 128),
    ]


def _query_paths(
    user32: ctypes.WinDLL,
) -> tuple[ctypes.Array[DISPLAYCONFIG_PATH_INFO], int] | None:
    """The active display paths and how many of them are filled."""
    sizes = user32.GetDisplayConfigBufferSizes
    sizes.argtypes = [
        ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.POINTER(ctypes.c_uint32),
    ]
    sizes.restype = ctypes.c_long
    query = user32.QueryDisplayConfig
    query.argtypes = [
        ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.POINTER(DISPLAYCONFIG_PATH_INFO),
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.POINTER(DISPLAYCONFIG_MODE_INFO),
        ctypes.c_void_p,
    ]
    query.restype = ctypes.c_long

    # The configuration may change between the two calls.
    for _ in range(3):
        num_paths = ctypes.c_uint32()
        num_modes = ctypes.c_uint32()
        if sizes(QDC_ONLY_ACTIVE_PATHS, num_paths, num_modes) != 0:
            return None
        paths = (DISPLAYCONFIG_PATH_INFO * num_paths.value)()
        modes = (DISPLAYCONFIG_MODE_INFO * num_modes.value)()
        result = query(
            QDC_ONLY_ACTIVE_PATHS, num_paths, paths, num_modes, modes, None
        )
        if result == 0:
            return paths, num_paths.value
        if result != ERROR_INSUFFICIENT_BUFFER:
            return None
    return None


def get_models() -> dict[str, str]:
    """Map the GDI device names to the monitor models, as far as known.

    The model is the friendly name that DisplayConfig reads from the
    EDID of the monitor, such as "DELL U2720Q". This is best effort: when
    the API fails, no model is known.
    """
    user32 = ctypes.WinDLL("user32")
    get_info = user32.DisplayConfigGetDeviceInfo
    get_info.argtypes = [ctypes.c_void_p]
    get_info.restype = ctypes.c_long

    found = _query_paths(user32)
    if found is None:
        return {}
    paths, count = found

    models = {}
    for path in paths[:count]:
        source = DISPLAYCONFIG_SOURCE_DEVICE_NAME()
        source.header.type = DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME
        source.header.size = ctypes.sizeof(source)
        source.header.adapterId = path.sourceAdapterId
        source.header.id = path.sourceId
        target = DISPLAYCONFIG_TARGET_DEVICE_NAME()
        target.header.type = DISPLAYCONFIG_DEVICE_INFO_GET_TARGET_NAME
        target.header.size = ctypes.sizeof(target)
        target.header.adapterId = path.targetAdapterId
        target.header.id = path.targetId
        if get_info(ctypes.byref(source)) != 0:
            continue
        if get_info(ctypes.byref(target)) != 0:
            continue
        if target.monitorFriendlyDeviceName:
            models[source.viewGdiDeviceName] = target.monitorFriendlyDeviceName
    return models
