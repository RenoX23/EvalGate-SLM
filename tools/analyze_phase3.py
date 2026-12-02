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
    print(f"Wrote {target}")


if __name__ == "__main__":
    main()
