"""Fetch the location and size of physical screens."""

from .common import Enumerator, Monitor
from .screeninfo import ScreenInfoError, get_monitors, get_primary_monitor

__all__ = [
    "Enumerator",
    "Monitor",
    "ScreenInfoError",
    "get_monitors",
    "get_primary_monitor",
]
