#!/usr/bin/env python3
"""Fail a commit whose message breaks the rules in CONTRIBUTING.md.

The subject is `module: imperative description`, at most 50 characters,
with no change type (`feat`, `fix`, ...) as its prefix and no period at
its end. A blank line follows, then a body wrapped at 72 characters,
without trailers such as `Co-Authored-By` or `Signed-off-by`.

prek runs it as a commit-msg hook with the file of the message. CI runs
it with --rev for each commit of a pull request.
"""

import argparse
import re
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

MAX_SUBJECT = 50
MAX_BODY = 72

# `module: description`. A module is spelled as its file or folder:
# lowercase, underscores within a name, `/` between folders, `+` between
# two modules.
SUBJECT_RE = re.compile(r"^[a-z0-9][a-z0-9_+./]*: \S")

# Conventional Commits types name a kind of change, not a module. Folder
# names such as `tests` or `workflows` are modules and pass.
CHANGE_TYPES = {
    "build",
    "chore",
    "ci",
    "docs",
    "feat",
    "fix",
    "perf",
    "refactor",
    "revert",
    "style",
    "test",
}

# A `Something-by: ...` trailer line, in any case.
TRAILER_RE = re.compile(r"^[A-Za-z]+(-[A-Za-z]+)*-by:", re.IGNORECASE)

# Subjects that git or a rebase writes itself.
EXEMPT_PREFIXES = ("Merge ", "Revert ", "fixup! ", "squash! ", "amend! ")


def message_lines(text: str) -> list[str]:
    """Return the lines of a commit message as git stores it.

    That is, without comment lines, the diff of `git commit -v` or
    trailing blank lines.
    """
    lines = []
    for line in text.splitlines():
        # `git commit -v` appends the diff below a scissors line.
        if line.startswith("#") and ">8" in line:
            break
        if not line.startswith("#"):
            lines.append(line)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def check(text: str) -> list[str]:
    """Return how a commit message breaks the rules, empty if it does not."""
    lines = message_lines(text)
    if not lines:
        return []

    errors = []
    subject = lines[0]
    if not subject.startswith(EXEMPT_PREFIXES):
        if len(subject) > MAX_SUBJECT:
            errors.append(
                f"subject is {len(subject)} characters (max {MAX_SUBJECT})"
            )
        head = subject.split(":")[0]
        if head.split("(")[0].strip().lower() in CHANGE_TYPES:
            errors.append(
                f"prefix `{head}` is a change type, not a module; name the"
                " module the change touches most"
            )
        elif not SUBJECT_RE.match(subject):
            if "," in head:
                errors.append(
                    f"prefix `{head}` separates modules with a comma; join"
                    " them with `+`"
                )
            else:
                errors.append(
                    "subject must open with a lowercase module prefix, as in"
                    " `windows: fix the device context leak`"
                )
        if subject.endswith("."):
            errors.append("subject ends with a period")
    if len(lines) > 1 and lines[1].strip():
        errors.append("second line must be blank (subject, blank, body)")
    for number, line in enumerate(lines[2:], start=3):
        if len(line) > MAX_BODY:
            errors.append(
                f"body line {number} is {len(line)} characters"
                f" (max {MAX_BODY})"
            )
        if TRAILER_RE.match(line):
            errors.append(f"body line {number} is a trailer; drop it")
    return errors


def main(argv: Sequence[str]) -> int:
    """Check the message file or --rev given in argv; return the exit code."""
    parser = argparse.ArgumentParser(prog=argv[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--rev", help="check the message of this commit")
    source.add_argument("message", nargs="?", help="the message file")
    args = parser.parse_args(argv[1:])

    if args.rev:
        # A fixed git command; only the revision comes from the caller.
        text = subprocess.run(  # noqa: S603
            ["git", "log", "-1", "--format=%B", args.rev],  # noqa: S607
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        where = args.rev
    else:
        text = Path(args.message).read_text(encoding="utf-8")
        where = "the commit message"

    errors = check(text)
    if errors:
        sys.stderr.write(f"{where} breaks the rules in CONTRIBUTING.md:\n")
        for error in errors:
            sys.stderr.write(f"  - {error}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
