import pytest

from screeninfo import Monitor


def test_diagonal_inches_from_the_physical_size() -> None:
    # A 32" 4K monitor, as xrandr reports it.
    monitor = Monitor(
        x=0, y=0, width=3840, height=2160, width_mm=698, height_mm=393
    )
    assert monitor.diagonal_inches == pytest.approx(31.54, abs=0.01)


@pytest.mark.parametrize(
    ("width_mm", "height_mm"), [(None, None), (0, 0), (698, None), (0, 393)]
)
def test_diagonal_inches_without_a_physical_size(
    width_mm: int | None, height_mm: int | None
) -> None:
    monitor = Monitor(
        x=0, y=0, width=800, height=600, width_mm=width_mm, height_mm=height_mm
    )
    assert monitor.diagonal_inches is None
