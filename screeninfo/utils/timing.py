"""The refresh rate of a video mode, from its timings."""


def refresh_rate(
    pixel_clock_hz: float,
    htotal: int,
    vtotal: int,
    *,
    interlaced: bool = False,
    line_repeat: int = 1,
) -> float | None:
    """The vertical frequency in Hz, None when the timings are empty.

    Interlaced modes send two fields for each frame and the rate counts
    fields, as xrandr and the kernel do. Double scan and vscan repeat
    each line, which line_repeat counts (2 for double scan).
    """
    if not pixel_clock_hz or not htotal or not vtotal:
        return None
    rate = pixel_clock_hz / (htotal * vtotal * max(line_repeat, 1))
    return rate * 2 if interlaced else rate
