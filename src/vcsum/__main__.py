"""Module execution for `python -m vcsum`."""

from __future__ import annotations

from .cli import run


def main() -> None:
    """Program entrypoint."""
    run()


if __name__ == "__main__":
    main()
