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
    return parser.parse_args()


def main() -> None:
    """Print each monitor on a line of its own."""
    args = parse_args()
    for monitor in get_monitors(args.enumerator):
        print(str(monitor))


if __name__ == "__main__":
    main()
