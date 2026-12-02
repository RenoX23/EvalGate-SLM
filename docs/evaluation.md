# Running evaluations and release checks

Install the development environment as described in the README. No keys or GPU
are needed for the rules and replay adapters. Real API inference is a subsequent
experiment; a replay run is never evidence of new model inference.

## Record a run

```sh
evalgate run --dataset data/support-v1.jsonl --provider rules --prompt v1 --output runs/rules-v1.json
evalgate run --dataset data/support-v1.jsonl --provider rules --prompt v2 --output runs/rules-v2.json
```

Output paths are exclusive: a prior run is never overwritten. Use a new filename
for a new attempt. A failed/aborted write can leave an incomplete artifact; the
gate rejects it. Run files are local by default and should be reviewed before
publication; arbitrary inputs/outputs may contain sensitive data.

Three prompt versions share the same task contract: v1 direct instruction, v2
few-shot examples from development or newly authored scenarios, and v3 adds a
final-output checklist. No private chain of thought is requested or recorded.
The customer message is a separate untrusted input. Rules ignore the prompt text,
so changing prompts for the rules adapter does not establish a prompt improvement.

Each run stores format/task version, dataset hash, selected split, prompt text/hash,
provider/model identity, effective provider parameters, timeout, UTC start time,
and per-case raw output, sanitized failure, elapsed adapter time and token usage.
Unknown usage stays null. The current offline adapters cannot report time to first
token or billable cost; those summary values stay null. Reported p95 uses nearest
rank over all attempt durations and measures adapter wall time, not production
serving latency. Failures remain in the denominator. Adapters enforce their own
network timeout; the synchronous runner detects overdue returns but cannot kill
a blocked third-party adapter. No retry loop can multiply request spend here.

Replay requires `--provider replay --responses PATH`. The JSON object must have
exactly the case IDs in the selected split. Each value is either
`{"text":"<raw JSON response>","error":null}` or
`{"text":null,"error":"timeout"}`. Supported failures are timeout, rate_limit,
transport_error and provider_error. Replay is only an offline testing adapter.

## Release gate

```sh
evalgate gate --dataset data/support-v1.jsonl --baseline runs/rules-v1.json --candidate runs/rules-v2.json
```

Exit codes: 0 passed; 1 evaluated but failed policy; 2 invalid input/configuration.
The example above fails: the rules baseline has only 42.5% held-out joint accuracy.
For a local mechanics check, `--fail-under 0.40` relaxes that floor; it does not
establish release readiness or model quality.

Default policy:

- Joint exact match at least 0.90 (`--fail-under`).
- Schema validity at least 0.99 (`--min-schema`).
- Neither metric may decline from baseline (`--max-drop 0`), expressed as an
  absolute fraction, not a relative percentage. Boundary values are inclusive.
- Any provider error in either run blocks release evidence even with relaxed floors.
- At least 200 held-out rows and 50 scenario groups are required. Small fixture
  tests must explicitly override `--min-cases` and `--min-groups`; they are not
  release-scale evidence. `policy_relaxed` marks any policy weaker than the defaults.

These are initial aggregate thresholds for these synthetic fixtures, not calibrated
production requirements. Labels, floors and tolerated regressions must be chosen
before a real comparison. The gate requires the held-out test split and identical
dataset/task/case identities. It rejects duplicate/missing/extra cases, changed
dataset bytes, prompt hash mismatches, invalid types, timestamps and nonfinite
numbers. Case order in run files does not matter. It recomputes scores from raw
outputs against the supplied dataset, and does not accept cached aggregate scores.

Scoring uses exact intent and order-reference matches. Invalid JSON or output
schema scores zero on all task metrics. Diagnostics may overlap: schema_error,
misclassification, incorrect_reference, hallucinated_field (reference absent from
input), adversarial_task_failure, and provider failure categories. Adversarial task
failure does not establish actual secret leakage or a causal injection failure.

The gate reports a paired joint-accuracy delta and a descriptive 95% percentile
bootstrap interval, resampling whole scenario groups (2,000 draws, fixed seed 0).
The gate uses point thresholds, not this interval. Correlated variants stay grouped;
few scenarios and synthetic labels limit interpretation. An interval containing
zero is not proof of equivalence. Neither artifacts nor hashes authenticate the
model execution; they support reproducibility, not tamper-proof evidence.

The report identifies both providers and prompt hashes, and flags `contains_replay`.
A passing offline replay check verifies gate mechanics, not a live model's quality.
