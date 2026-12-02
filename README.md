# EvalGate-SLM

Evaluate changes to a support-triage LLM before release, using recorded quality,
latency, cost, and failure evidence.

## Status

The CLI validates versioned synthetic support fixtures, records provider runs and
applies a regression gate. The recorded Groq experiment completed 788 requests;
the dashboard and public deployment remain to be built. No fine-tuning, routing
or production cost-saving claim is made.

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

## Recorded model results

[Results and limitations](docs/results.md) include raw artifacts, the frozen plan,
its interrupted-run amendment, and offline reproduction instructions.

On 200 synthetic held-out rows representing 50 scenario groups, joint exact match
was 42.5% for rules, 81.5% for GPT-OSS 20B/few-shot, 82.5% for 20B/checklist,
and 92.5% for GPT-OSS 120B/direct. The 120B candidate had 100% schema validity and
passed the configured aggregate gate. It still missed 7 of 50 adversarial cases;
that pass does not establish production readiness or security. The two complete
20B configurations failed policy. The interrupted 20B/direct run is reported as
incomplete, with no full-set score.

```sh
python tools/analyze_phase3.py
```

This recomputes the recorded analysis without API keys or network requests.

The [Phase 3 audit](docs/audits/phase-3.md) records independent recomputation,
verification and remaining limitations.
