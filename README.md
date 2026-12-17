screeninfo
----------

[![Build](https://github.com/rr-/screeninfo/actions/workflows/build.yml/badge.svg)](https://github.com/rr-/screeninfo/actions/workflows/build.yml)

Fetch location and size of physical screens.

### Supported environments

- MS Windows
- MS Windows: Cygwin
- GNU/Linux: X11 (through Xinerama)
- GNU/Linux: DRM (experimental)
- OSX: (through AppKit)
- WSL without an X server (through powershell.exe)
- Browser: Python in Pyodide or pygbag (the one screen of the page)

I don't plan on testing OSX or other environments myself. For this reason,
I strongly encourage pull requests.

### Installation

```
pip install screeninfo
```

### Usage

```python
from screeninfo import get_monitors

for m in get_monitors():
    print(str(m))
```

```python
from screeninfo import get_primary_monitor

print(str(get_primary_monitor()))
```

**Output**:

```text
Monitor(x=3840, y=0, width=3840, height=2160, width_mm=1420, height_mm=800, name='HDMI-0', is_primary=False, model=None, refresh_rate=None, is_active=True)
Monitor(x=0, y=0, width=3840, height=2160, width_mm=708, height_mm=399, name='DP-0', is_primary=True, model=None, refresh_rate=None, is_active=True)
```

```text
Monitor(x=0, y=0, width=3840, height=2160, width_mm=708, height_mm=399, name='DP-0', is_primary=True, model=None, refresh_rate=None, is_active=True)
```

### Forcing environment

In some cases (emulating X server on Cygwin etc.) you might want to specify the
driver directly. You can do so by passing extra parameter to `get_monitors()`
like this:

```python
from screeninfo import get_monitors, Enumerator

for m in get_monitors(Enumerator.OSX):
    print(str(m))
```

Available drivers:

- `windows`: Windows
- `cygwin`: Windows, from Cygwin
- `xrandr`: X11 with the RandR extension
- `xinerama`: X11 with the Xinerama extension
- `drm`: Linux kernel modesetting, without a display server
- `osx`: macOS
- `wsl`: WSL without WSLg, through `powershell.exe`
- `browser`: Python in a browser through Emscripten (Pyodide, pygbag)

# Contributing


```sh
git clone https://github.com/rr-/screeninfo.git # clone this repo
cd screeninfo
uv sync # to install the local venv
uv run prek install # to set up the git hooks
uv run pytest # to run the tests
```

This project uses [uv](https://docs.astral.sh/uv/) for packaging,
install instructions at [uv#installation](https://docs.astral.sh/uv/getting-started/installation/)
