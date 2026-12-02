"""Command-line entry point."""

import argparse
from collections.abc import Sequence
from importlib.metadata import version


def main(argv: Sequence[str] | None = None) -> int:
    """Parse command-line arguments and return an exit status."""
    parser = argparse.ArgumentParser(
        prog="evalgate", description="Reproducible support-triage evaluation and regression gates."
    )
    parser.add_argument("--version", action="version", version=version("evalgate-slm"))
    parser.parse_args(argv)
    parser.print_help()
    return 0
