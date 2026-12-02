# EvalGate-SLM

Evaluate changes to a support-triage LLM before release, using recorded quality,
latency, cost, and failure evidence.

## Status

Foundation verified locally and in hosted CI. The CLI now validates versioned
synthetic support fixtures, records provider runs and applies a regression gate.
Real model comparisons, dashboard, and deployment are planned; no model-quality
or cost-saving results are claimed.

Foundation verification and the independent audit verdict are recorded in
[the Phase 0 audit](docs/audits/phase-0.md).

## Development

Requires Python 3.11 or later. From the repository root:

```sh
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` on PowerShell or
`source .venv/bin/activate` on Linux/macOS, then run:

```sh
python -m pip install -e ".[dev]"
python -m evalgate --help
python -m evalgate baseline --dataset data/support-v1.jsonl
python -m ruff check .
python -m ruff format --check .
python -m mypy
python -m pytest
python -m build
```

The foundation has no runtime dependencies and requires no API keys or GPU.
Development dependencies require package-index access during installation.

## Delivery

1. Establish the package, checks, and CI.
2. Define the triage schema, labeled dataset splits, and rules baseline.
3. Build the evaluation runner and regression gate.
4. Record controlled model experiments and analyze failures and trade-offs.
5. Deploy the observatory and publish reproducible results and limitations.

Each phase requires an independent audit before the next begins. Fine-tuning and
routing experiments depend on suitable data, compute, and measurable confidence.

Local planning documents and environment files are ignored by Git. Never put
credentials in source code, datasets, logs, or evaluation artifacts.

## Evaluation fixtures

The [task contract](docs/task.md) defines labels, extraction rules and metrics.
The [data card](data/README.md) explains provenance and limits: the 200 held-out
synthetic rows represent 50 scenario groups, with separate development, validation
and drift sets. They are pipeline fixtures, not a production benchmark or adequate
fine-tuning data. The keyword baseline deliberately misses paraphrases, negation
and instruction overrides. Its results are recorded in `results/baseline-v1.json`.

The [Phase 1 audit](docs/audits/phase-1.md) records verification and limitations.

## Regression checks

[Evaluation commands and policy](docs/evaluation.md) describe versioned prompts,
offline rules/replay runs, strict output scoring, telemetry and paired release gates.
Defaults require 90% joint accuracy, 99% schema validity and no baseline regression.
The existing rules baseline fails that quality floor; a passing mechanics test with
relaxed thresholds is not a release-quality result.

The [Phase 2 audit](docs/audits/phase-2.md) records the gate verification and
independent review.
