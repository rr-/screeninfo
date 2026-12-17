"""The public API: list the monitors with the first enumerator that works."""

from screeninfo import enumerators
from screeninfo.common import Enumerator, Monitor, ScreenInfoError

ENUMERATOR_MAP = {
    Enumerator.Windows: enumerators.windows,
    Enumerator.Cygwin: enumerators.cygwin,
    Enumerator.Xrandr: enumerators.xrandr,
    Enumerator.Xinerama: enumerators.xinerama,
    Enumerator.DRM: enumerators.drm,
    Enumerator.OSX: enumerators.osx,
    Enumerator.WSL: enumerators.wsl,
    Enumerator.Browser: enumerators.browser,
}


def get_monitors(
    name: Enumerator | str | None = None,
) -> list[Monitor]:
    """Returns a list of :class:`Monitor` objects based on active monitors."""
    if name is not None:
        return list(ENUMERATOR_MAP[Enumerator(name)].enumerate_monitors())

    reasons = []
    for enumerator in ENUMERATOR_MAP:
        try:
            monitors = get_monitors(enumerator)
        except Exception as error:
            reasons.append(
                f"{enumerator.value}: {type(error).__name__}: {error}"
            )
            continue
        if monitors:
            return monitors
        reasons.append(f"{enumerator.value}: found no monitors")

    msg = "No enumerators available"
    if reasons:
        msg += "\n" + "\n".join(f"  {reason}" for reason in reasons)
    raise ScreenInfoError(msg)


def get_primary_monitor() -> Monitor:
    """Returns the primary monitor by :class:`Monitor`."""
    for monitor in get_monitors():
        if monitor.is_primary:
            return monitor
    msg = "No primary monitor"
    raise ScreenInfoError(msg)
