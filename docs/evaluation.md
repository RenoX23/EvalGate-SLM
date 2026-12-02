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
Unknown usage stays null. Billable cost and time to first token stay null.
Groq runs separately report estimated uncached list cost using recorded token
usage and dated price assumptions; this is not an invoice or a free-tier charge.
Reported p95 uses nearest
rank over all attempt durations and measures adapter wall time, not production
serving latency. Failures remain in the denominator. Adapters enforce their own
network timeout; the synchronous runner detects overdue returns but cannot kill
a blocked third-party adapter. No retry loop can multiply request spend here.
Unattempted cases after a stopped batch remain in the quality denominator but are
excluded from latency. Attempted and unattempted counts are reported separately.
Full-run network p95 is reported only when every attempt has a network duration.
The recorded study captured network durations for returned completions but not
early HTTP-rejected outcomes. Those historical gaps remain unknown. The adapter
now also retains sanitized failure timing for subsequent collections. Adapter
wall-time p95 includes client pacing and must not be used to rank model-only speed.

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

## Bounded Groq inference

Put `GROQ_API_KEY=...` in a local ignored `.env`, or configure the process environment
(which takes precedence). The literal file loader does not execute commands,
interpolate variables or read unrelated secrets. Do not commit or paste credentials.

```sh
evalgate run --dataset data/support-v1.jsonl --provider groq --model openai/gpt-oss-20b --prompt v1 --max-requests 200 --max-cost-usd 0.25 --interval 3.2 --output runs/groq-20b-v1.json
```

The official Groq HTTPS endpoint is fixed; redirects are never followed. The
adapter sends system and customer messages separately, no tools, temperature 0,
seed 0, JSON object mode, low reasoning effort, a bounded output-token cap and no
reasoning-content logs. It records actual response model, backend fingerprint,
request ID, finish reason, network time and reported usage. The provider only
promises best-effort determinism, not identical results on every repeated call.

The adapter reserves a conservative cost estimate before sending, using UTF-8 byte
counts plus framing allowance and the maximum output tokens. It cannot enforce a
provider invoice cap; use account spend limits for that. Limits include already
attempted failed requests. No request is retried automatically. Permanent HTTP
errors, rate limits and exhausted budgets stop further dispatch; unattempted cases
are explicitly marked failed. The transport bounds response size and uses an I/O
deadline after connection setup (DNS resolution is subject to OS behavior).
One precise exception is an observed HTTP 400 with code `json_validate_failed`:
this is a schema failure (`invalid_output`), not a batch configuration failure.
The adapter records only the whitelisted code/status, never the provider error
message or `failed_generation`, and does not retry the case. Other 400 errors still
stop dispatch. Unknown historical failures are not retrospectively reclassified.

Before any request, the CLI exclusively reserves the output and journal paths.
Each outcome is flushed and fsynced to a companion `.journal.jsonl`. A crash leaves
an incomplete output rejected by the gate, and completed responses in the journal.
An interrupted in-flight request may have been charged even without a checkpoint;
its status is unknown. There is no automatic resumption or resend of those cases.
Inspect the journal before any manual recovery. Completed artifacts in the frozen
experiment are validated and reused, not sent again.
Journals and the local dispatch ledger are ignored by Git; publish reviewed completed
run artifacts for reproducibility. The experiment pre-scans all completed spending
before dispatch and rejects missing reserved outputs or orphan journals. Deleting
all local spend evidence prevents reliable accounting and requires manual review.

The frozen plan is `experiments/phase3-plan.json`. `python tools/run_phase3.py
--execute` requires the key and may send real requests; it is never run in CI.
`python tools/analyze_phase3.py` rebuilds the recorded analysis offline.

Provider references: [API](https://console.groq.com/docs/api-reference),
[models/pricing](https://console.groq.com/docs/models),
[rate limits](https://console.groq.com/docs/rate-limits), verified 2026-12-02.
