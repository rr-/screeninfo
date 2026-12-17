"""Print the monitors, as `python -m screeninfo [enumerator]`."""

import argparse

from screeninfo.common import Enumerator

from .screeninfo import get_monitors


def parse_args() -> argparse.Namespace:
    """Read the enumerator to use from the command line."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "enumerator", nargs="?", choices=[item.value for item in Enumerator]
    )
    parser.add_argument(
        "--include-inactive",
        action="store_true",
        help="also list monitors that are connected but not active",
    )
    return parser.parse_args()


def main() -> None:
    """Print each monitor on a line of its own."""
    args = parse_args()
    monitors = get_monitors(
        args.enumerator, include_inactive=args.include_inactive
    )
    for monitor in monitors:
        print(str(monitor))


if __name__ == "__main__":
    main()
