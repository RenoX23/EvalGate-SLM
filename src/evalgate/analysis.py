"""Recompute experiment summaries from validated raw run artifacts."""

import hashlib
from pathlib import Path

from evalgate.gate import Policy, compare
from evalgate.runs import load_run, summarize_run
from evalgate.scoring import score


def analyze_runs(dataset: Path, paths: list[Path]) -> dict[str, object]:
    """Keep provenance and error examples alongside aggregate metrics."""
    if not paths or len(set(paths)) != len(paths):
        raise ValueError("analysis requires distinct run paths")
    reports: list[dict[str, object]] = []
    identities: set[tuple[str, str, str, str]] = set()
    digests: set[str] = set()
    for path in paths:
        run, cases = load_run(path, dataset)
        identity = (
            str(run.provider["kind"]),
            str(run.provider["model"]),
            run.prompt.sha256,
            run.split,
        )
        if identity in identities:
            raise ValueError("duplicate model/prompt/split run in analysis")
        identities.add(identity)
        digests.add(run.dataset_sha256)
        outcomes = run.outcome_map()
        records = {item.case_id: item for item in run.outcomes}
        errors: list[dict[str, object]] = []
        for case in cases:
            metadata = records[case.case_id].response_metadata
            result = score(case, *outcomes[case.case_id])
            if not result.joint_correct:
                errors.append(
                    {
                        "case_id": case.case_id,
                        "scenario_id": case.scenario_id,
                        "slice": case.slice,
                        "attempted": not (metadata and metadata.get("attempted") is False),
                        "failures": list(result.failures),
                    }
                )
        fingerprints = sorted(
            {
                str(item.response_metadata["system_fingerprint"])
                for item in run.outcomes
                if item.response_metadata and item.response_metadata.get("system_fingerprint")
            }
        )
        summary = summarize_run(run, cases)
        complete = summary["unattempted_count"] == 0
        if not complete:
            summary = {
                "status": "incomplete",
                "planned_count": len(cases),
                "attempted_count": summary["attempted_count"],
                "unattempted_count": summary["unattempted_count"],
                "full_set_quality": None,
                "full_set_latency": None,
                "full_set_cost": None,
                "dispatched_failures": sum(
                    bool(item.error)
                    and not (
                        item.response_metadata and item.response_metadata.get("attempted") is False
                    )
                    for item in run.outcomes
                ),
            }
        reports.append(
            {
                "file": path.name,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "model": run.provider["model"],
                "provider": run.provider["kind"],
                "prompt_version": run.prompt.version,
                "prompt_sha256": run.prompt.sha256,
                "parameters": run.provider["parameters"],
                "split": run.split,
                "started_at": run.started_at,
                "backend_fingerprints": fingerprints,
                "summary": summary,
                "coverage_complete": complete,
                "errors": errors,
            }
        )
    if len(digests) != 1:
        raise ValueError("mixed datasets in analysis")
    return {
        "analysis_version": 1,
        "dataset_sha256": next(iter(digests)),
        "runs": reports,
        "limitations": [
            "Synthetic fixtures, with correlated within-scenario variants, not production data.",
            "One inference per case/configuration; no across-run variability measured.",
            "List-price cost estimates are not billing statements; cached discounts ignored.",
            "Network time includes TLS and response download, not model-only processing.",
            "Test/drift sets differ; the score delta does not establish causal drift.",
        ],
    }


def paired_comparisons(dataset: Path, pairs: dict[str, tuple[Path, Path]]) -> dict[str, object]:
    """Use the same held-out gate for baseline, prompt and model comparisons."""
    return {name: compare(dataset, old, new, Policy()) for name, (old, new) in pairs.items()}
