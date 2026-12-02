# EvalGate-SLM

Evaluate changes to a support-triage LLM before release, using recorded quality,
latency, cost, and failure evidence.

## Status

Foundation verified locally and in hosted CI. The installed CLI currently provides help and version
information. Dataset, evaluation runner, model comparisons, dashboard, and deployment
are planned; no model-quality or cost-saving results are claimed.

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
