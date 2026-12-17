from unittest import mock

import pytest

from screeninfo import Enumerator, Monitor, ScreenInfoError, get_monitors


def test_get_monitors_without_enumerators() -> None:
    with (
        mock.patch("screeninfo.screeninfo.ENUMERATOR_MAP", {}),
        pytest.raises(ScreenInfoError),
    ):
        get_monitors()


def test_get_monitors_handles_faulty_enumerator() -> None:
    enumerator = mock.Mock(
        enumerate_monitors=mock.Mock(side_effect=ImportError("no ctypes"))
    )
    with mock.patch(
        "screeninfo.screeninfo.ENUMERATOR_MAP",
        {Enumerator.Windows: enumerator},
    ):
        with pytest.raises(
            ScreenInfoError, match="windows: ImportError: no ctypes"
        ):
            get_monitors()
        enumerator.enumerate_monitors.assert_called_once()


def test_get_monitors_ignores_enumerator_that_produces_no_results() -> None:
    enumerator = mock.Mock(enumerate_monitors=mock.Mock(return_value=[]))
    with mock.patch(
        "screeninfo.screeninfo.ENUMERATOR_MAP",
        {Enumerator.Windows: enumerator},
    ):
        with pytest.raises(
            ScreenInfoError, match="windows: found no monitors"
        ):
            get_monitors()
        enumerator.enumerate_monitors.assert_called_once()


def test_get_monitors_uses_working_enumerator() -> None:
    enumerator = mock.Mock(
        enumerate_monitors=mock.Mock(
            return_value=[Monitor(x=0, y=0, width=800, height=600)]
        )
    )
    with mock.patch(
        "screeninfo.screeninfo.ENUMERATOR_MAP",
        {Enumerator.Windows: enumerator},
    ):
        monitors = get_monitors()
        assert len(monitors) == 1
        assert monitors[0].x == 0
        assert monitors[0].y == 0
        assert monitors[0].width == 800
        assert monitors[0].height == 600
        enumerator.enumerate_monitors.assert_called_once()


def test_get_monitors_uses_first_working_enumerator() -> None:
    enumerator1 = mock.Mock(
        enumerate_monitors=mock.Mock(side_effect=ImportError)
    )
    enumerator2 = mock.Mock(
        enumerate_monitors=mock.Mock(
            return_value=[Monitor(x=0, y=0, width=800, height=600)]
        )
    )
    enumerator3 = mock.Mock(
        enumerate_monitors=mock.Mock(side_effect=ImportError)
    )
    with mock.patch(
        "screeninfo.screeninfo.ENUMERATOR_MAP",
        {
            Enumerator.Windows: enumerator1,
            Enumerator.Xinerama: enumerator2,
            Enumerator.DRM: enumerator3,
        },
    ):
        monitors = get_monitors()
        assert len(monitors) == 1
        assert monitors[0].x == 0
        assert monitors[0].y == 0
        assert monitors[0].width == 800
        assert monitors[0].height == 600
        enumerator1.enumerate_monitors.assert_called_once()
        enumerator2.enumerate_monitors.assert_called_once()
        enumerator3.enumerate_monitors.assert_not_called()


@pytest.mark.parametrize("param", ["windows", Enumerator.Windows])
def test_get_monitors_with_concrete_enumerator(
    param: str | Enumerator,
) -> None:
    enumerator = mock.Mock(
        enumerate_monitors=mock.Mock(
            return_value=[Monitor(x=0, y=0, width=800, height=600)]
        )
    )
    with mock.patch(
        "screeninfo.screeninfo.ENUMERATOR_MAP",
        {Enumerator.Windows: enumerator},
    ):
        monitors = get_monitors(param)
        assert len(monitors) == 1
        assert monitors[0].x == 0
        assert monitors[0].y == 0
        assert monitors[0].width == 800
        assert monitors[0].height == 600
        enumerator.enumerate_monitors.assert_called_once()


def test_get_monitors_with_invalid_enumerator() -> None:
    enumerator = mock.Mock(
        enumerate_monitors=mock.Mock(
            return_value=[Monitor(x=0, y=0, width=800, height=600)]
        )
    )
    with (
        mock.patch(
            "screeninfo.screeninfo.ENUMERATOR_MAP",
            {Enumerator.Windows: enumerator},
        ),
        pytest.raises(ValueError, match="is not a valid Enumerator"),
    ):
        get_monitors("Invalid")


def test_get_monitors_with_unlisted_enumerator() -> None:
    enumerator = mock.Mock(
        enumerate_monitors=mock.Mock(
            return_value=[Monitor(x=0, y=0, width=800, height=600)]
        )
    )
    with (
        mock.patch(
            "screeninfo.screeninfo.ENUMERATOR_MAP",
            {Enumerator.Windows: enumerator},
        ),
        pytest.raises(KeyError),
    ):
        get_monitors(Enumerator.OSX)


def make_enumerator(*, supports_inactive: bool) -> mock.Mock:
    """Build an enumerator that lists one more monitor when asked to."""
    active = Monitor(x=0, y=0, width=1, height=1)
    inactive = Monitor(x=0, y=0, width=0, height=0, is_active=False)

    def enumerate_monitors(*, include_inactive: bool = False) -> list[Monitor]:
        return [active, inactive] if include_inactive else [active]

    enumerator = mock.Mock(enumerate_monitors=enumerate_monitors)
    enumerator.SUPPORTS_INACTIVE = supports_inactive
    return enumerator


def test_get_monitors_skips_inactive_monitors_by_default() -> None:
    enumerator = make_enumerator(supports_inactive=True)
    with mock.patch(
        "screeninfo.screeninfo.ENUMERATOR_MAP", {Enumerator.Xrandr: enumerator}
    ):
        assert [m.is_active for m in get_monitors()] == [True]


def test_get_monitors_includes_inactive_monitors_on_request() -> None:
    enumerator = make_enumerator(supports_inactive=True)
    with mock.patch(
        "screeninfo.screeninfo.ENUMERATOR_MAP", {Enumerator.Xrandr: enumerator}
    ):
        monitors = get_monitors(include_inactive=True)
        forced = get_monitors("xrandr", include_inactive=True)
    assert [m.is_active for m in monitors] == [True, False]
    assert monitors == forced


def test_get_monitors_forced_enumerator_cannot_list_inactive() -> None:
    enumerator = make_enumerator(supports_inactive=False)
    with (
        mock.patch(
            "screeninfo.screeninfo.ENUMERATOR_MAP",
            {Enumerator.Xinerama: enumerator},
        ),
        pytest.raises(ScreenInfoError, match="xinerama cannot list"),
    ):
        get_monitors("xinerama", include_inactive=True)


def test_get_monitors_falls_back_to_one_that_cannot_list_inactive() -> None:
    failing = mock.Mock(
        enumerate_monitors=mock.Mock(side_effect=OSError("no lib")),
        SUPPORTS_INACTIVE=True,
    )
    plain = make_enumerator(supports_inactive=False)
    with mock.patch(
        "screeninfo.screeninfo.ENUMERATOR_MAP",
        {Enumerator.Xrandr: failing, Enumerator.Xinerama: plain},
    ):
        monitors = get_monitors(include_inactive=True)
    assert [m.is_active for m in monitors] == [True]
