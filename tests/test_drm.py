import os
from types import SimpleNamespace
from unittest import mock

import pytest

from screeninfo import Monitor
from screeninfo.enumerators import drm

DRM_MODE_CONNECTED = 1
DRM_MODE_DISCONNECTED = 2
CONNECTOR_DISPLAYPORT = 10
CONNECTOR_HDMIA = 11
CARD = "/dev/dri/card0"
FD = 99


def make_connector(
    connector_type: int, *, connection: int, crtc: SimpleNamespace | None
) -> SimpleNamespace:
    """Build a stand-in for a DrmModeConnector."""
    encoder = SimpleNamespace(crtc=crtc) if crtc else None
    return SimpleNamespace(
        connector_type=connector_type,
        connector_type_id=1,
        connection=connection,
        mmWidth=600,
        mmHeight=340,
        encoder=encoder,
    )


@pytest.fixture
def card(monkeypatch: pytest.MonkeyPatch) -> list[SimpleNamespace]:
    """Fake libdrm and /dev/dri/card0, which has the returned connectors."""
    connectors: list[SimpleNamespace] = []
    library = mock.Mock()
    library.drmModeGetResources.return_value = SimpleNamespace(
        contents=SimpleNamespace(connectors=connectors)
    )
    monkeypatch.setattr(drm, "load_library", lambda _name: library)

    def fake_open(path: str, _flags: int) -> int:
        if path != CARD:
            raise FileNotFoundError(path)
        return FD

    monkeypatch.setattr(os, "open", fake_open)
    monkeypatch.setattr(os, "close", lambda _fd: None)
    return connectors


def test_enumerate_monitors_lists_lit_connectors_only(
    card: list[SimpleNamespace],
) -> None:
    mode = SimpleNamespace(
        clock=148_500, htotal=2200, vtotal=1125, flags=0, vscan=0
    )
    lit = SimpleNamespace(
        x=1920, y=0, width=2560, height=1440, mode_valid=1, mode=mode
    )
    card.append(
        make_connector(
            CONNECTOR_DISPLAYPORT, connection=DRM_MODE_CONNECTED, crtc=lit
        )
    )
    card.append(
        make_connector(
            CONNECTOR_HDMIA, connection=DRM_MODE_CONNECTED, crtc=None
        )
    )
    assert list(drm.enumerate_monitors()) == [
        Monitor(
            x=1920,
            y=0,
            width=2560,
            height=1440,
            width_mm=600,
            height_mm=340,
            name="DP-1",
            refresh_rate=60.0,
        )
    ]


def test_enumerate_monitors_lists_connected_but_unlit_connectors(
    card: list[SimpleNamespace],
) -> None:
    no_mode = SimpleNamespace(x=0, y=0, width=0, height=0, mode_valid=0)
    card.append(
        make_connector(
            CONNECTOR_DISPLAYPORT, connection=DRM_MODE_CONNECTED, crtc=no_mode
        )
    )
    card.append(
        make_connector(
            CONNECTOR_HDMIA, connection=DRM_MODE_CONNECTED, crtc=None
        )
    )
    card.append(
        make_connector(
            CONNECTOR_HDMIA, connection=DRM_MODE_DISCONNECTED, crtc=None
        )
    )
    assert list(drm.enumerate_monitors(include_inactive=True)) == [
        Monitor(
            x=0,
            y=0,
            width=0,
            height=0,
            width_mm=600,
            height_mm=340,
            name=name,
            is_primary=False,
            is_active=False,
        )
        for name in ("DP-1", "HDMI-A-1")
    ]
