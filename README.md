# EvalGate-SLM

Evaluate changes to a support-triage LLM before release, using recorded quality,
latency, cost, and failure evidence.

**[Open the live dashboard](https://evalgate-slm.vercel.app)** · No sign-in required.

![Live dashboard showing recorded quality comparisons and the release decision](docs/screenshots/overview-light.png)

<details>
<summary>Night mode</summary>

![The same deployed dashboard in dark mode](docs/screenshots/overview-dark.png)

</details>

## Status

The CLI validates versioned synthetic support fixtures, records provider runs and
applies a regression gate. The recorded Groq experiment completed 788 requests;
the local dashboard supports inspection, comparisons, policy experiments and a
bounded local live playground. The public dashboard is deployed on Vercel;
paid inference remains local-only. No fine-tuning, routing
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

Recorded results, the CLI and tests require no API keys or GPU. The dashboard
uses pinned FastAPI, Pydantic and Uvicorn dependencies to serve and validate the
existing Python engine. Installation requires package-index access.

## Local dashboard

Requires Node.js 24.11.0 and npm in addition to the Python setup above. Build once:

```sh
npm --prefix web ci
npm --prefix web run build
python tools/serve_dashboard.py
```

Open **http://127.0.0.1:8000**. On PowerShell use `npm.cmd` if script execution
policy blocks `npm`. Subsequent runs need only the Python server command. Run
commands from the repository root. The server binds to loopback only.

- **Overview:** recorded quality, coverage, release verdicts and separate drift fixtures.
- **Compare:** paired case changes, exact prompts, latency, token usage and cost estimates.
- **Case explorer:** search and filter inputs, expected labels, exact outputs and errors.
- **Release gate:** adjust thresholds against saved outputs and export the verdict as JSON.
- **Playground:** one optional live diagnostic with model and prompt controls.

Light and dark themes follow the system initially; your selected theme persists
in this browser. All recorded views work without credentials. To enable the live
playground, place `GROQ_API_KEY=...` in the ignored root `.env` (or environment),
then start `python tools/serve_dashboard.py --live`. Messages are sent to Groq
only when you click **Run one live request**. Use synthetic text.

Live calls are limited to one concurrent request, 25 shared requests per UTC day
and $0.05 of conservative daily reservations. Reservations persist in ignored
`runtime/playground.sqlite3`; failures remain reserved and no retries are sent.
Reservations are not bills. A custom message has no accuracy score; a matching
recorded example gets a single-case label check, never a benchmark score. Live
responses do not alter the recorded study. This is a local workbench; public live
access is deliberately disabled in the deployed demo.

The [deployment guide](docs/deployment.md) records the production entry point,
reproduction steps and public/local feature boundary.

Frontend checks: `npm --prefix web run lint`, `npm --prefix web run format:check`
and `npm --prefix web run build`. Development: start the Python server, then
`npm --prefix web run dev`; Vite proxies `/api` to port 8000.

[Architecture and request flow](docs/architecture.md) explain the shared Python
engine and the boundary between recorded evidence and live diagnostics. The
[local dashboard audit](docs/audits/phase-4-local.md) records verification and
the local milestone's limitations. The [release audit](docs/audits/phase-4.md)
records the public checks, CI evidence and final independent PASS.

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

[Portfolio statements](docs/portfolio-evidence.md) retain the
synthetic-data qualifier and the limits behind each measured result.
