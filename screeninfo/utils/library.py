"""Loading of shared C libraries."""

import ctypes
import ctypes.util

from screeninfo.common import ScreenInfoError


def load_library(name: str) -> ctypes.CDLL:
    """Load the C library name, as ctypes.util.find_library() finds it."""
    path = ctypes.util.find_library(name)
    if not path:
        raise ScreenInfoError("Could not load " + name)
    return ctypes.cdll.LoadLibrary(path)
