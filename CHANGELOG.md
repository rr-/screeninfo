# 0.9.0 (2026-12-17)

- Dropped support for Python 3.10 and older
- Fixed the Windows enumerator failing on 64-bit Python, where window
  and device handles were truncated (#30, #73, #91)
- Fixed a device context leaking on every call on Windows
- Fixed heap corruption in the xrandr enumerator (#92)
- Made the xrandr and xinerama enumerators safe to call from several
  threads at once
- Changed `get_primary_monitor()` to raise `ScreenInfoError` instead of
  `IndexError` when no monitor is primary
- Added docstrings and complete type annotations
- Fixed the drm enumerator giving up at the first card without
  resources, such as on a Raspberry Pi 4 (#67)
- Fixed the drm enumerator failing on outputs that are connected but
  not lit
- Added the reason each enumerator failed to the "No enumerators
  available" error (#31)
- Dropped the Cython dependency on macOS (#39)
- Added `Monitor.diagonal_inches`, the diagonal from the physical size
  (#78)
- Stopped the Windows enumerator from making the whole process DPI
  aware, which broke the scaling of tkinter and dearpygui windows; only
  the calling thread is aware while it lists the monitors (#74, #87)
- Added `Monitor.model`, the monitor model such as "DELL U2720Q", on
  Windows; `name` stays the device name such as `\\.\DISPLAY1` (#50)
- Added `Monitor.refresh_rate`, in Hz, on Windows, xrandr and drm (#79)
- Added the `wsl` enumerator, which lists the monitors of the Windows
  host in WSL without an X server (#62)
- Added the monitor name on macOS (#86)
- Added the physical size of monitors on macOS (#75, #84)
- Changed `Monitor.y` on macOS to count down from the top of the
  primary monitor like on other systems, which changes it for monitors
  other than the primary (#63)
- Added the `browser` enumerator for Python under Emscripten, in
  Pyodide and pygbag (#83)
- Added `Monitor.is_active` (#38, #90)
- Added the `include_inactive` parameter to `get_monitors()`, which also
  lists connected monitors that are turned off, on xrandr and drm
  (#38, #90)

# 0.8.1 (2022-09-09)

- Added typing information

# 0.8 (2021-12-04)

- Started tracking changes
- Switched to poetry
- Added ignoring of enumerators that work, but return no valid monitors
- Added `ScreenInfoError` to list of top-level symbols
