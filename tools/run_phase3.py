"""Execute the frozen experiment with checkpointed outcomes and no duplicate resends."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from evalgate.config import groq_api_key
from evalgate.experiment import preflight_artifacts, reserve_dispatch
from evalgate.groq import GroqProvider
from evalgate.prompts import get_prompt
from evalgate.providers import RulesProvider
from evalgate.runs import Outcome, execute_to_file, load_run, selected_cases, summarize_run

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Only run after an explicit command; any failure stops the experiment."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", required=True)
    args = parser.parse_args()
    if not args.execute:
        return
    plan = json.loads((ROOT / "experiments/phase3-plan.json").read_text())
    dataset = ROOT / plan["dataset"]
    if hashlib.sha256(dataset.read_bytes()).hexdigest() != plan["dataset_sha256"]:
        raise ValueError("experiment dataset changed")
    output = ROOT / "results/experiments/phase3-v1"
    output.mkdir(parents=True, exist_ok=True)
    # Preserve the already completed authentication/validation batch without resending it.
    initial = ROOT / "runs/phase3-validation-20b-v1.json"
    initial_target = output / "20b-v1-validation.json"
    if initial.exists() and not initial_target.exists():
        original, _ = load_run(initial, dataset)
        if original.provider["model"] != "openai/gpt-oss-20b" or original.split != "validation":
            raise ValueError("unexpected initial validation run")
        shutil.copyfile(initial, initial_target)
    ordered_paths = []
    for split in plan["splits"]:
        ordered_paths.extend(
            output / f"{candidate['model'].rsplit('-', 1)[-1]}-{candidate['prompt']}-{split}.json"
            for candidate in plan["candidates"]
        )
    ledger = output / "dispatch-ledger.jsonl"
    amendment = json.loads((ROOT / "experiments/phase3-amendment-1.json").read_text())
    acknowledged = {amendment["interrupted_run"]: amendment["sha256"]}
    existing, total_requests, total_reserved = preflight_artifacts(
        dataset,
        ordered_paths,
        plan["max_requests_total"],
        plan["max_reserved_cost_usd_total"],
        ledger,
        acknowledged,
    )
    for split in plan["splits"]:
        _, cases = selected_cases(dataset, split)
        baseline_path = output / f"rules-{split}.json"
        if not baseline_path.exists():
            execute_to_file(dataset, split, get_prompt("v1"), RulesProvider(), baseline_path)
        for candidate in plan["candidates"]:
            model, prompt_id = candidate["model"], candidate["prompt"]
            short = model.rsplit("-", 1)[-1]
            path = output / f"{short}-{prompt_id}-{split}.json"
            if path.exists():
                run, _ = load_run(path, dataset)
                if (
                    run.provider["kind"] != "groq"
                    or run.provider["model"] != model
                    or run.prompt != get_prompt(prompt_id)
                    or run.split != split
                ):
                    raise ValueError("existing run does not match frozen candidate")
                print(f"REUSE {path.name}", flush=True)
            else:
                if total_requests + len(cases) > plan["max_requests_total"]:
                    raise ValueError("experiment request cap exceeded")
                remaining = plan["max_reserved_cost_usd_total"] - total_reserved
                budget = min(plan["max_reserved_cost_usd_per_run"], remaining)
                provider = GroqProvider(
                    groq_api_key(ROOT / ".env"),
                    model,
                    len(cases),
                    budget,
                    candidate["interval_seconds"],
                    plan["max_completion_tokens"],
                )
                completed = 0

                def progress(
                    outcome: Outcome, name: str = path.name, count: int = len(cases)
                ) -> None:
                    nonlocal completed
                    completed += 1
                    if completed % 10 == 0 or outcome.error:
                        print(
                            f"PROGRESS {name} {completed}/{count} error={outcome.error}",
                            flush=True,
                        )

                print(f"START {path.name} cases={len(cases)}", flush=True)
                reserve_dispatch(ledger, path)
                run = execute_to_file(
                    dataset,
                    split,
                    get_prompt(prompt_id),
                    provider,
                    path,
                    plan["timeout_seconds"],
                    progress,
                )
            if path not in existing:
                total_requests += run.provider["requests_attempted"]
                total_reserved += run.provider["conservative_reserved_usd"]
            if (
                total_requests > plan["max_requests_total"]
                or total_reserved > plan["max_reserved_cost_usd_total"]
            ):
                raise ValueError("recorded experiment exceeds plan caps")
            metrics = summarize_run(run, cases)
            if metrics["unattempted_count"]:
                print(
                    f"INCOMPLETE {path.name}: {metrics['attempted_count']} attempted, "
                    f"{metrics['unattempted_count']} not attempted; no full-set quality claim",
                    flush=True,
                )
            else:
                print(
                    f"DONE {path.name} {json.dumps(metrics['overall'], sort_keys=True)}", flush=True
                )
            if any(item.error and item.error != "invalid_output" for item in run.outcomes):
                if acknowledged.get(path.name) != hashlib.sha256(path.read_bytes()).hexdigest():
                    raise ValueError("provider errors recorded; inspect evidence before continuing")
    print(
        f"COMPLETE requests={total_requests} conservative_reserved_usd={total_reserved:.6f}",
        flush=True,
    )


if __name__ == "__main__":
    main()
