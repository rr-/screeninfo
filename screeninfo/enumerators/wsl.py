"""Monitors from Windows, asked through powershell.exe, in WSL."""

from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

from screeninfo.common import Monitor, ScreenInfoError

if TYPE_CHECKING:
    from collections.abc import Iterable

OSRELEASE_PATH = Path("/proc/sys/kernel/osrelease")
# Compiling the helper type makes PowerShell take a second or two.
TIMEOUT_SECONDS = 30

# SetProcessDPIAware makes this PowerShell process report physical pixels
# and not the virtualized ones. Each screen is flattened to plain fields,
# as ConvertTo-Json would otherwise nest every property of Bounds.
SCRIPT = """
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -Namespace ScreenInfo -Name Dpi -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll")]
public static extern bool SetProcessDPIAware();
'@
[void][ScreenInfo.Dpi]::SetProcessDPIAware()
$screens = @([System.Windows.Forms.Screen]::AllScreens | ForEach-Object {
    [pscustomobject]@{
        DeviceName = $_.DeviceName
        Primary = $_.Primary
        X = $_.Bounds.X
        Y = $_.Bounds.Y
        Width = $_.Bounds.Width
        Height = $_.Bounds.Height
    }
})
ConvertTo-Json -InputObject $screens -Compress
"""


def is_wsl() -> bool:
    """Whether this Linux kernel is the one of WSL."""
    try:
        release = OSRELEASE_PATH.read_text()
    except OSError:
        return False
    return "microsoft" in release.lower()


def parse_monitors(output: str) -> list[Monitor]:
    """Turn the JSON that the PowerShell script prints into monitors."""
    try:
        screens = json.loads(output)
    except json.JSONDecodeError as error:
        msg = f"powershell.exe printed no valid JSON: {error}"
        raise ScreenInfoError(msg) from error
    if isinstance(screens, dict):
        screens = [screens]
    try:
        return [
            Monitor(
                x=screen["X"],
                y=screen["Y"],
                width=screen["Width"],
                height=screen["Height"],
                name=screen["DeviceName"],
                is_primary=screen["Primary"],
            )
            for screen in screens
        ]
    except (KeyError, TypeError) as error:
        msg = f"powershell.exe printed unexpected JSON: {error!r}"
        raise ScreenInfoError(msg) from error


def enumerate_monitors() -> Iterable[Monitor]:
    """List the monitors of the Windows host that runs this WSL."""
    if not is_wsl():
        msg = "not running in WSL"
        raise ScreenInfoError(msg)

    # -EncodedCommand takes UTF-16LE in base64, which spares the script
    # from the quoting rules of the Windows command line.
    encoded = base64.b64encode(SCRIPT.encode("utf-16-le")).decode("ascii")
    command = [
        "powershell.exe",
        "-NoProfile",
        "-NonInteractive",
        "-EncodedCommand",
        encoded,
    ]
    try:
        result = subprocess.run(  # noqa: S603
            command,
            capture_output=True,
            check=False,
            timeout=TIMEOUT_SECONDS,
        )
    except FileNotFoundError as error:
        msg = "powershell.exe was not found; is Windows interop disabled?"
        raise ScreenInfoError(msg) from error
    except subprocess.TimeoutExpired as error:
        msg = f"powershell.exe did not answer in {TIMEOUT_SECONDS} seconds"
        raise ScreenInfoError(msg) from error
    except OSError as error:
        msg = f"powershell.exe could not run: {error}"
        raise ScreenInfoError(msg) from error

    if result.returncode != 0:
        stderr = result.stderr.decode("utf-8", "replace").strip()
        msg = f"powershell.exe failed with code {result.returncode}: {stderr}"
        raise ScreenInfoError(msg)
    # utf-8-sig: PowerShell may start its output with a byte order mark.
    return parse_monitors(result.stdout.decode("utf-8-sig", "replace"))
