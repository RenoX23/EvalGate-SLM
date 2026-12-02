"""Command-line entry point."""

import argparse
import json
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path

from evalgate.report import baseline_report


def main(argv: Sequence[str] | None = None) -> int:
    """Parse command-line arguments and return an exit status."""
    parser = argparse.ArgumentParser(
        prog="evalgate", description="Reproducible support-triage evaluation and regression gates."
    )
    parser.add_argument("--version", action="version", version=version("evalgate-slm"))
    commands = parser.add_subparsers(dest="command")
    baseline = commands.add_parser(
        "baseline", help="validate fixtures and score the rules baseline"
    )
    baseline.add_argument("--dataset", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "baseline":
        try:
            report = baseline_report(args.dataset)
        except (OSError, ValueError) as exc:
            parser.exit(2, f"error: {exc}\n")
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    parser.print_help()
    return 0
