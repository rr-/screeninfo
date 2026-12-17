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


def test_model_is_none_by_default_and_shown_in_the_repr() -> None:
    monitor = Monitor(x=0, y=0, width=800, height=600)
    assert monitor.model is None
    assert repr(monitor).endswith("refresh_rate=None, is_active=True)")
    monitor = Monitor(x=0, y=0, width=800, height=600, model="DELL U2720Q")
    assert repr(monitor).endswith("refresh_rate=None, is_active=True)")


def test_refresh_rate_is_none_by_default_and_shown_in_the_repr() -> None:
    monitor = Monitor(x=0, y=0, width=800, height=600)
    assert monitor.refresh_rate is None
    assert "model=None, refresh_rate=None, is_active=True)" in repr(monitor)
    monitor = Monitor(x=0, y=0, width=800, height=600, refresh_rate=59.94)
    assert repr(monitor).endswith("refresh_rate=59.94, is_active=True)")
