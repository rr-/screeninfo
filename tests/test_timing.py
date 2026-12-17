import pytest

from screeninfo.utils.timing import refresh_rate


def test_progressive_mode() -> None:
    # 1920x1080 at 60 Hz, CEA timings.
    assert refresh_rate(148_500_000, 2200, 1125) == pytest.approx(60)


def test_ntsc_rate_is_not_rounded() -> None:
    assert refresh_rate(148_351_648, 2200, 1125) == pytest.approx(
        59.94, abs=0.001
    )


def test_interlaced_mode_counts_fields() -> None:
    # 1920x1080i: 2200x1125 at 74.25 MHz is 30 frames, 60 fields.
    assert refresh_rate(
        74_250_000, 2200, 1125, interlaced=True
    ) == pytest.approx(60)


def test_repeated_lines_lower_the_rate() -> None:
    assert refresh_rate(25_175_000, 800, 525, line_repeat=2) == pytest.approx(
        25_175_000 / 800 / 525 / 2
    )


@pytest.mark.parametrize("args", [(0, 2200, 1125), (1, 0, 1125), (1, 2, 0)])
def test_empty_timings_have_no_rate(args: tuple[int, int, int]) -> None:
    assert refresh_rate(*args) is None
