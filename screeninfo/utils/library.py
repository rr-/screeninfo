import ctypes.util
from typing import Any

from screeninfo.common import ScreenInfoError


def load_library(name: str) -> Any:
    path = ctypes.util.find_library(name)
    if not path:
        raise ScreenInfoError("Could not load " + name)
    return ctypes.cdll.LoadLibrary(path)
