import importlib.util
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).parent.parent / "tools" / "check_commit_msg.py"
_spec = importlib.util.spec_from_file_location("check_commit_msg", SCRIPT_PATH)
assert _spec is not None
assert _spec.loader is not None
check_commit_msg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_commit_msg)
check = check_commit_msg.check


@pytest.mark.parametrize(
    "message",
    [
        "windows: declare the Win32 signatures for ctypes",
        "windows+xrandr: release handles\n\nBody text.",
        "workflows: run prek",
        "readme: list the accepted monitor driver names",
        "Merge pull request #93 from someone/branch",
        "fixup! windows: declare the Win32 signatures",
        "",
    ],
)
def test_accepts(message: str) -> None:
    assert check(message) == []


@pytest.mark.parametrize(
    ("message", "error"),
    [
        ("fix(xrandr): pass screen_resources", "change type"),
        ("feat: add get_primary_monitor", "change type"),
        ("ci: fix windows builds", "change type"),
        ("docs: add changelog", "change type"),
        ("Add a blue noise pattern", "module prefix"),
        ("windows, xrandr: release handles", "comma"),
        ("windows: release handles.", "period"),
        ("windows: " + "x" * 50, "subject is 59 characters"),
        ("windows: fix\nbody right away", "second line must be blank"),
        ("windows: fix\n\n" + "x" * 73, "body line 3 is 73 characters"),
        ("windows: fix\n\nCo-Authored-By: Someone <a@b.c>", "trailer"),
        ("windows: fix\n\nSigned-off-by: Someone <a@b.c>", "trailer"),
    ],
)
def test_rejects(message: str, error: str) -> None:
    errors = check(message)
    assert any(error in line for line in errors), errors


def test_ignores_comments_and_verbose_diff() -> None:
    message = (
        "windows: fix the leak\n"
        "\n"
        "# Please enter the commit message for your changes.\n"
        "# ------------------------ >8 ------------------------\n"
        "diff --git a/" + "x" * 100 + "\n"
    )
    assert check(message) == []


def test_main_reads_message_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "COMMIT_EDITMSG"
    path.write_text("fix: something\n", encoding="utf-8")
    assert check_commit_msg.main(["check_commit_msg", str(path)]) == 1
    assert "change type" in capsys.readouterr().err
