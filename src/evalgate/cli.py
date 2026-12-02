"""Command-line entry point."""

import argparse
import json
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path

from evalgate.config import groq_api_key
from evalgate.dataset import SPLITS
from evalgate.gate import Policy, compare
from evalgate.groq import PRICING, GroqProvider
from evalgate.prompts import PROMPTS, get_prompt
from evalgate.providers import Provider, ReplayProvider, RulesProvider
from evalgate.report import baseline_report
from evalgate.runs import execute_to_file, selected_cases, summarize_run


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
    run = commands.add_parser("run", help="record rules, replay or bounded Groq outcomes")
    run.add_argument("--dataset", type=Path, required=True)
    run.add_argument("--split", choices=SPLITS, default="test")
    run.add_argument("--provider", choices=("rules", "replay", "groq"), default="rules")
    run.add_argument("--responses", type=Path)
    run.add_argument("--prompt", choices=tuple(PROMPTS), default="v1")
    run.add_argument("--timeout", type=float, default=30)
    run.add_argument("--output", type=Path, required=True)
    run.add_argument("--model", choices=tuple(PRICING), default="openai/gpt-oss-20b")
    run.add_argument("--max-requests", type=int)
    run.add_argument("--max-cost-usd", type=float, default=0.25)
    run.add_argument("--interval", type=float, default=2.1)
    gate = commands.add_parser("gate", help="compare compatible held-out runs")
    gate.add_argument("--dataset", type=Path, required=True)
    gate.add_argument("--baseline", type=Path, required=True)
    gate.add_argument("--candidate", type=Path, required=True)
    gate.add_argument("--fail-under", type=float, default=0.90)
    gate.add_argument("--min-schema", type=float, default=0.99)
    gate.add_argument("--max-drop", type=float, default=0)
    gate.add_argument("--min-cases", type=int, default=200)
    gate.add_argument("--min-groups", type=int, default=50)
    args = parser.parse_args(argv)
    if args.command in ("run", "gate"):
        try:
            if args.command == "run":
                if (args.provider == "replay") != (args.responses is not None):
                    raise ValueError("--responses is required only for replay")
                _, cases = selected_cases(args.dataset, args.split)
                if args.output.exists():
                    raise ValueError("output already exists; choose a new run path before spending")
                provider: Provider = (
                    ReplayProvider(args.responses, {case.case_id for case in cases})
                    if args.provider == "replay"
                    else RulesProvider()
                )
                if args.provider == "groq":
                    if args.max_requests is None or args.max_requests < len(cases):
                        raise ValueError("Groq requires --max-requests covering the selected split")
                    provider = GroqProvider(
                        groq_api_key(),
                        args.model,
                        args.max_requests,
                        args.max_cost_usd,
                        args.interval,
                    )
                result = execute_to_file(
                    args.dataset,
                    args.split,
                    get_prompt(args.prompt),
                    provider,
                    args.output,
                    args.timeout,
                )
                print(json.dumps(summarize_run(result, cases), indent=2, sort_keys=True))
                return 0
            comparison = compare(
                args.dataset,
                args.baseline,
                args.candidate,
                Policy(
                    args.fail_under, args.min_schema, args.max_drop, args.min_cases, args.min_groups
                ),
            )
            print(json.dumps(comparison, indent=2, sort_keys=True))
            return 0 if comparison["passed"] else 1
        except (OSError, ValueError) as exc:
            parser.exit(2, f"error: {exc}\n")
    if args.command == "baseline":
        try:
            report = baseline_report(args.dataset)
        except (OSError, ValueError) as exc:
            parser.exit(2, f"error: {exc}\n")
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    parser.print_help()
    return 0
