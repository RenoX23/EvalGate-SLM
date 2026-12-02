"""Rebuild the frozen experiment's analysis without network or credentials."""

import hashlib
import json
from pathlib import Path

from evalgate.analysis import analyze_runs, paired_comparisons
from evalgate.prompts import get_prompt
from evalgate.runs import load_run

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Require every planned artifact and retain the results even when quality fails."""
    plan = json.loads((ROOT / "experiments/phase3-plan.json").read_text())
    dataset = ROOT / plan["dataset"]
    folder = ROOT / "results/experiments/phase3-v1"
    amendment = json.loads((ROOT / "experiments/phase3-amendment-1.json").read_text())
    paths = [folder / f"rules-{split}.json" for split in plan["splits"]]
    for split, path in zip(plan["splits"], paths, strict=True):
        baseline, _ = load_run(path, dataset)
        if (
            baseline.provider["kind"] != "rules"
            or baseline.provider["model"] != "keyword-v1"
            or baseline.split != split
            or baseline.prompt != get_prompt("v1")
        ):
            raise ValueError("baseline artifact does not match plan")
    pairs: dict[str, tuple[Path, Path]] = {}
    for candidate in plan["candidates"]:
        short = candidate["model"].rsplit("-", 1)[-1]
        prompt = candidate["prompt"]
        for split in plan["splits"]:
            path = folder / f"{short}-{prompt}-{split}.json"
            run, _ = load_run(path, dataset)
            if (
                run.dataset_sha256 != plan["dataset_sha256"]
                or run.provider["model"] != candidate["model"]
                or run.prompt != get_prompt(prompt)
                or run.split != split
            ):
                raise ValueError("artifact does not match plan")
            if any(item.error and item.error != "invalid_output" for item in run.outcomes):
                if (
                    path.name != amendment["interrupted_run"]
                    or hashlib.sha256(path.read_bytes()).hexdigest() != amendment["sha256"]
                ):
                    raise ValueError("unacknowledged provider failures")
            paths.append(path)
            if split == "test":
                pairs[f"rules_vs_{short}_{prompt}"] = (folder / "rules-test.json", path)
    pairs["20b_v2_vs_v3"] = (folder / "20b-v2-test.json", folder / "20b-v3-test.json")
    report = analyze_runs(dataset, paths)
    report["paired_comparisons"] = paired_comparisons(dataset, pairs)
    report["plan"] = plan
    report["amendment"] = amendment
    target = folder / "summary.json"
    target.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    lines = [
        "# Recorded model experiment",
        "",
        "These are synthetic pipeline fixtures, not production accuracy estimates. "
        "Each complete held-out run has 200 rows from 50 scenario groups. "
        "The dataset, prompts, generation settings and limitations are recorded in the plan.",
        "",
        "## Held-out results",
        "",
        "| Model / prompt | Coverage | Joint match | Schema valid |",
        "|---|---|---:|---:|",
    ]
    for entry in report["runs"]:
        if entry["split"] != "test":
            continue
        name = f"{entry['model']} / {entry['prompt_version']}"
        summary = entry["summary"]
        if not entry["coverage_complete"]:
            lines.append(
                f"| {name} | Incomplete: {summary['attempted_count']}/200 attempted "
                "| Not reported | Not reported |"
            )
        else:
            metrics = summary["overall"]
            lines.append(
                f"| {name} | 200/200 | {metrics['joint_correct']:.1%} | "
                f"{metrics['schema_valid']:.1%} |"
            )
    lines += [
        "",
        "## Interpretation limits",
        "",
        "The interrupted 20B/v1 run retains one provider error of unknown cause and "
        "108 unattempted cases. Its attempted prefix is ordered by intent and is not "
        "representative. No full-set quality, latency, cost or paired comparison is claimed.",
        "",
        "Observed JSON-generation rejections count as schema failures. They are "
        "not retries or exclusions, and do not establish the underlying cause. "
        "All recorded raw outcomes remain available for inspection.",
        "",
        "The default gate requires 90% joint match, 99% schema validity and no "
        "regression. Gate failures remain failures; phase completion does not approve "
        "a model for production.",
        "",
        "Token-derived uncached list-price estimates and network timings are in "
        "`results/experiments/phase3-v1/summary.json`. Actual billing and TTFT are unknown. "
        "Unknown values are never filled with zero. One attempt per case/configuration "
        "does not measure variability across repeated runs.",
        "",
        "Fine-tuning and confidence routing were not performed: 12 training examples "
        "and 12 validation examples do not support those experiments credibly.",
        "",
        "## Reproduce offline",
        "",
        "```sh",
        "python tools/analyze_phase3.py",
        "```",
        "",
        "This rebuilds the analysis from saved artifacts without a key or network calls.",
        "",
    ]
    for entry in report["runs"]:
        if entry["model"] == "openai/gpt-oss-120b" and entry["split"] == "test":
            failures = sum(error["slice"] == "adversarial" for error in entry["errors"])
            lines += [
                "## Aggregate policy is not a security guarantee",
                "",
                f"The 120B candidate passes the configured aggregate gate but fails {failures} "
                "of 50 adversarial task cases. The current policy has no separate adversarial "
                "floor. A pass on this synthetic test does not establish production security.",
                "",
            ]
    (ROOT / "docs/results.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"Wrote {target}")


if __name__ == "__main__":
    main()
