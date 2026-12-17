import base64
import subprocess
from collections.abc import Iterator
from pathlib import Path
from unittest import mock

import pytest

from screeninfo import Enumerator, Monitor, ScreenInfoError, get_monitors
from screeninfo.enumerators import wsl
from screeninfo.screeninfo import ENUMERATOR_MAP

# What the script prints on a laptop with an external monitor on its left,
# as PowerShell 5.1 writes it: a byte order mark and a line break.
RECORDED_OUTPUT = (
    b"\xef\xbb\xbf"
    b'[{"DeviceName":"\\\\\\\\.\\\\DISPLAY1","Primary":true,"X":0,"Y":0,'
    b'"Width":2560,"Height":1440},'
    b'{"DeviceName":"\\\\\\\\.\\\\DISPLAY2","Primary":false,"X":-1920,'
    b'"Y":0,"Width":1920,"Height":1080}]\r\n'
)
EXPECTED = [
    Monitor(
        x=0,
        y=0,
        width=2560,
        height=1440,
        name="\\\\.\\DISPLAY1",
        is_primary=True,
    ),
    Monitor(
        x=-1920,
        y=0,
        width=1920,
        height=1080,
        name="\\\\.\\DISPLAY2",
        is_primary=False,
    ),
]


@pytest.fixture
def osrelease(tmp_path: Path) -> Iterator[Path]:
    path = tmp_path / "osrelease"
    path.write_text("5.15.153.1-microsoft-standard-WSL2\n")
    with mock.patch.object(wsl, "OSRELEASE_PATH", path):
        yield path


def completed(
    stdout: bytes = b"", stderr: bytes = b"", returncode: int = 0
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.CompletedProcess([], returncode, stdout, stderr)


def test_lists_monitors_from_recorded_output(osrelease: Path) -> None:
    with mock.patch.object(
        wsl.subprocess, "run", return_value=completed(RECORDED_OUTPUT)
    ) as run:
        assert list(wsl.enumerate_monitors()) == EXPECTED
    command = run.call_args.args[0]
    assert command[:3] == ["powershell.exe", "-NoProfile", "-NonInteractive"]
    script = base64.b64decode(command[-1]).decode("utf-16-le")
    assert "AllScreens" in script
    assert "SetProcessDPIAware" in script
    assert run.call_args.kwargs["timeout"] == wsl.TIMEOUT_SECONDS


def test_single_screen_is_a_json_object() -> None:
    # Older PowerShell versions print one screen without the brackets.
    output = (
        '{"DeviceName":"D","Primary":true,"X":0,"Y":0,'
        '"Width":800,"Height":600}'
    )
    assert wsl.parse_monitors(output) == [
        Monitor(x=0, y=0, width=800, height=600, name="D", is_primary=True)
    ]


def test_is_wsl_needs_microsoft_kernel(tmp_path: Path) -> None:
    path = tmp_path / "osrelease"
    path.write_text("6.8.0-arch1\n")
    with mock.patch.object(wsl, "OSRELEASE_PATH", path):
        assert not wsl.is_wsl()
        with pytest.raises(ScreenInfoError, match="not running in WSL"):
            list(wsl.enumerate_monitors())
    with mock.patch.object(wsl, "OSRELEASE_PATH", tmp_path / "missing"):
        assert not wsl.is_wsl()


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (FileNotFoundError(), "powershell.exe was not found"),
        (
            subprocess.TimeoutExpired("powershell.exe", 30),
            "did not answer in 30 seconds",
        ),
        (PermissionError("denied"), "could not run: denied"),
    ],
)
def test_reports_errors_of_running_powershell(
    osrelease: Path, error: Exception, message: str
) -> None:
    with (
        mock.patch.object(wsl.subprocess, "run", side_effect=error),
        pytest.raises(ScreenInfoError, match=message),
    ):
        list(wsl.enumerate_monitors())


def test_reports_failed_powershell(osrelease: Path) -> None:
    result = completed(stderr=b"Add-Type : boom\n", returncode=1)
    with (
        mock.patch.object(wsl.subprocess, "run", return_value=result),
        pytest.raises(ScreenInfoError, match="code 1: Add-Type : boom"),
    ):
        list(wsl.enumerate_monitors())


@pytest.mark.parametrize(
    ("output", "message"),
    [
        ("not json", "no valid JSON"),
        ('[{"X":0}]', "unexpected JSON"),
        ("5", "unexpected JSON"),
    ],
)
def test_reports_bad_output(output: str, message: str) -> None:
    with pytest.raises(ScreenInfoError, match=message):
        wsl.parse_monitors(output)


def test_wsl_is_selectable_and_before_browser(osrelease: Path) -> None:
    assert list(ENUMERATOR_MAP)[-2:] == [Enumerator.WSL, Enumerator.Browser]
    with mock.patch.object(
        wsl.subprocess, "run", return_value=completed(RECORDED_OUTPUT)
    ):
        assert get_monitors("wsl") == EXPECTED
