"""The public API: list the monitors with the first enumerator that works."""

from typing import Any, cast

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


def can_list_inactive(enumerator: Enumerator) -> bool:
    """Tell whether the enumerator can list inactive monitors."""
    return getattr(ENUMERATOR_MAP[enumerator], "SUPPORTS_INACTIVE", False)


def list_monitors(
    enumerator: Enumerator, *, include_inactive: bool
) -> list[Monitor]:
    """List the monitors of one enumerator, passing include_inactive on."""
    module = ENUMERATOR_MAP[enumerator]
    if include_inactive:
        # Only the modules with SUPPORTS_INACTIVE take the parameter.
        return list(
            cast("Any", module).enumerate_monitors(include_inactive=True)
        )
    return list(module.enumerate_monitors())


def get_monitors(
    name: Enumerator | str | None = None,
    *,
    include_inactive: bool = False,
) -> list[Monitor]:
    """Returns a list of :class:`Monitor` objects based on active monitors.

    With include_inactive, also lists the monitors that are connected but
    not lit, as Monitors whose is_active is False, whose position and
    size are 0 and whose is_primary is False. Only some enumerators can
    tell, those that set SUPPORTS_INACTIVE: the others list the active
    monitors only. Forcing an enumerator that cannot raises
    :class:`ScreenInfoError`, as the request cannot be met.
    """
    if name is not None:
        enumerator = Enumerator(name)
        if include_inactive and not can_list_inactive(enumerator):
            msg = f"{enumerator.value} cannot list inactive monitors"
            raise ScreenInfoError(msg)
        return list_monitors(enumerator, include_inactive=include_inactive)

    reasons = []
    for enumerator in ENUMERATOR_MAP:
        try:
            monitors = list_monitors(
                enumerator,
                include_inactive=include_inactive
                and can_list_inactive(enumerator),
            )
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
