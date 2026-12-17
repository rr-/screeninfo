from screeninfo import enumerators
from screeninfo.common import Enumerator, Monitor, ScreenInfoError

ENUMERATOR_MAP = {
    Enumerator.Windows: enumerators.windows,
    Enumerator.Cygwin: enumerators.cygwin,
    Enumerator.Xrandr: enumerators.xrandr,
    Enumerator.Xinerama: enumerators.xinerama,
    Enumerator.DRM: enumerators.drm,
    Enumerator.OSX: enumerators.osx,
}


def get_monitors(
    name: Enumerator | str | None = None,
) -> list[Monitor]:
    """Returns a list of :class:`Monitor` objects based on active monitors."""
    if name is not None:
        return list(ENUMERATOR_MAP[Enumerator(name)].enumerate_monitors())

    for enumerator in ENUMERATOR_MAP:
        try:
            monitors = get_monitors(enumerator)
        except Exception:
            monitors = []

        if monitors:
            return monitors

    raise ScreenInfoError("No enumerators available")


def get_primary_monitor() -> Monitor:
    """Returns the primary monitor by :class:`Monitor`."""
    return [m for m in get_monitors() if m.is_primary][0]
