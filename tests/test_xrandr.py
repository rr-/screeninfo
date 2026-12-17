from collections.abc import Generator
from contextlib import contextmanager
from types import SimpleNamespace
from unittest import mock

import pytest

from screeninfo import Monitor
from screeninfo.enumerators import xrandr

RR_DISCONNECTED = 1


def make_output(
    name: bytes, crtc: int, connection: int = xrandr.RR_CONNECTED
) -> SimpleNamespace:
    """Build a stand-in for a pointer to an XRROutputInfo."""
    return SimpleNamespace(
        contents=SimpleNamespace(
            name=name,
            crtc=crtc,
            connection=connection,
            mm_width=600,
            mm_height=340,
        )
    )


@pytest.fixture
def lib(monkeypatch: pytest.MonkeyPatch) -> mock.Mock:
    """Fake Xrandr with an active, an unlit and a disconnected output."""
    outputs = {
        10: make_output(b"DP-1", crtc=100),
        11: make_output(b"DVI-I-1-1", crtc=0),
        12: make_output(b"HDMI-1", crtc=0, connection=RR_DISCONNECTED),
    }
    crtc = SimpleNamespace(
        contents=SimpleNamespace(
            x=0,
            y=0,
            width=1920,
            height=1080,
            mode=5,
            outputs=SimpleNamespace(contents=SimpleNamespace(value=10)),
        )
    )
    library = mock.Mock()
    library.XRRGetScreenResourcesCurrent.return_value = SimpleNamespace(
        contents=SimpleNamespace(
            noutput=3,
            outputs=[10, 11, 12],
            nmode=1,
            modes=[
                SimpleNamespace(
                    id=5,
                    dotClock=148_500_000,
                    hTotal=2200,
                    vTotal=1125,
                    modeFlags=0,
                )
            ],
        )
    )
    library.XRRGetOutputInfo.side_effect = lambda _d, _r, output: outputs[
        output
    ]
    library.XRRGetCrtcInfo.return_value = crtc
    library.XRRGetOutputPrimary.return_value = 10
    monkeypatch.setattr(xrandr, "load_library", lambda _name: library)

    @contextmanager
    def open_display() -> Generator[tuple[mock.Mock, int]]:
        yield mock.Mock(), 1

    monkeypatch.setattr(xrandr, "open_display", open_display)
    return library


def test_enumerate_monitors_lists_active_monitors(lib: mock.Mock) -> None:
    assert list(xrandr.enumerate_monitors()) == [
        Monitor(
            x=0,
            y=0,
            width=1920,
            height=1080,
            width_mm=600,
            height_mm=340,
            name="DP-1",
            is_primary=True,
            refresh_rate=60.0,
        )
    ]
    assert lib.XRRFreeOutputInfo.call_count == 3


def test_enumerate_monitors_lists_connected_outputs_without_crtc(
    lib: mock.Mock,
) -> None:
    monitors = list(xrandr.enumerate_monitors(include_inactive=True))
    assert [(m.name, m.is_active) for m in monitors] == [
        ("DP-1", True),
        ("DVI-I-1-1", False),
    ]
    assert monitors[1] == Monitor(
        x=0,
        y=0,
        width=0,
        height=0,
        width_mm=600,
        height_mm=340,
        name="DVI-I-1-1",
        is_primary=False,
        is_active=False,
    )
    assert lib.XRRFreeOutputInfo.call_count == 3
