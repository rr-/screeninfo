# Contributing

## Setup

The checks run through [prek](https://prek.j178.dev), configured in
`prek.toml`:

```
prek install
```

This installs both the pre-commit hooks (the ruff linter and formatter)
and the commit-msg hook. `prek run -a` runs the checks on every file.

## Commits

- Subject: `module: imperative description`, at most 50 characters, no
  period at the end. The module is the file or folder that the change
  touches most, spelled as its name: `windows`, `xrandr`, `osx`,
  `common`, `tests`, `workflows`, `readme`. Two modules equally:
  `windows+xrandr`. Never a change type (`feat`, `fix`, `chore`, `ci`,
  `docs`, ...).
- A blank line, then a body wrapped at 72 characters that says what
  changed and why, without repeating the subject.
- No trailers (`Co-Authored-By`, `Signed-off-by`).
- One commit does one thing. Split a commit that does several.
- Every commit stands on its own: the checks pass and the tests are
  green.

- A change that users notice (a fix, a feature, a dropped Python
  version, a different exception) adds a line to the Unreleased section
  of `CHANGELOG.md` in the same commit, in the past tense of the lines
  below it.

The commit-msg hook (`tools/check_commit_msg.py`) enforces the subject,
wrapping and trailer rules. CI checks every commit of a pull request
the same way.
