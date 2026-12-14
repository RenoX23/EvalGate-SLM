<div align="center">

<h1>
  <img src="docs/assets/evalgate-wordmark.svg" alt="EvalGate-SLM" width="640" />
</h1>

<h3>Evaluate · Compare · Decide — Evidence before release</h3>

<p>
  An evaluation workspace for support-triage language models.<br />
  Compare model and prompt changes, inspect failures, and test release policies against recorded evidence.
</p>

<p>
  <a href="https://github.com/RenoX23/EvalGate-SLM/actions/workflows/ci.yml"><img src="https://img.shields.io/badge/python-3.11%20%7C%203.12-3776AB?logo=python&amp;logoColor=white" alt="Python 3.11 and 3.12 tested in CI" /></a>
  <a href="https://github.com/RenoX23/EvalGate-SLM/actions/workflows/ci.yml"><img src="https://github.com/RenoX23/EvalGate-SLM/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status" /></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/code%20style-Ruff-D7FF64?logo=ruff&amp;logoColor=white" alt="Code style: Ruff" /></a>
  <a href="tests/"><img src="https://img.shields.io/badge/testing-pytest-0A9EDC?logo=pytest&amp;logoColor=white" alt="Testing: pytest" /></a>
</p>

<p>
  <a href="https://evalgate-slm.vercel.app"><strong>Live dashboard</strong></a> ·
  <a href="docs/results.md">Recorded results</a> ·
  <a href="docs/architecture.md">Architecture</a>
</p>

<p><sub>No sign-in required. Public comparisons use saved outputs; paid inference is available locally.</sub></p>

</div>

---

## Why this project exists

A support-triage model must identify what a customer needs and extract the correct order reference. A wrong intent can route a request to the wrong workflow; a wrong reference can associate it with another order. Valid JSON alone does not establish either field's correctness.

Changing a prompt or choosing a smaller model can alter those failures. EvalGate makes that decision inspectable: run the same labeled cases, retain the exact responses and errors, then check whether the candidate meets explicit quality requirements.

The project evaluates a bounded task: return an `intent` and an `order_id`. The six intents are `refund`, `delivery`, `cancel`, `account`, `other`, and `needs_review`. Ambiguous requests, missing references, negation, and instructions embedded in customer text all have defined expected behavior.

## The dashboard

The overview connects the selected configuration's quality and coverage to its release verdict. The screenshots below show the deployed application with recorded results.

![EvalGate light theme: model quality comparisons, held-out coverage and the release decision](docs/screenshots/overview-light.png)

<details>
<summary>View the night theme</summary>

![The deployed EvalGate overview in dark mode](docs/screenshots/overview-dark.png)

</details>

The workspace supports five workflows:

| View | What you can do |
|---|---|
| **Overview** | Select a configuration, filter ordinary/edge/adversarial cases, and inspect quality, coverage, policy verdicts and separate drift results |
| **Compare runs** | Compare two configurations on the same cases; inspect regressions, improvements, exact prompts, timing, token usage and cost estimates |
| **Case explorer** | Search inputs and filter failures; open a case to inspect expected fields, raw output, failure categories and request evidence |
| **Release gate** | Change quality thresholds, recompute the verdict against saved outputs, reset the policy and export a JSON report |
| **Playground** | Inspect model and prompt controls; run one bounded live diagnostic in the local application |

For a short walkthrough, start with **Compare runs** and compare the two complete 20B configurations. Open a regressed case, then use **Release gate** to compare the 120B candidate with the same baseline. Policy changes send no new model requests and never overwrite the published results.

Both themes preserve the same evidence. The layout adapts to narrow screens, and the browser remembers your theme selection.

## What the experiment found

The recorded study contains **788 actual Groq requests**, with no automatic retries. Each complete held-out run evaluates the same **200 synthetic rows from 50 scenario groups**. Joint match means both output fields exactly match the reference; schema validity checks the required JSON structure.

| Configuration | Held-out coverage | Joint match | Schema valid | Default policy |
|---|---:|---:|---:|---|
| Keyword rules | 200/200 | 42.5% | 100.0% | Below quality floor |
| GPT-OSS 20B / direct | 92/200 attempted | Withheld | Withheld | Blocked: incomplete |
| GPT-OSS 20B / few-shot | 200/200 | 81.5% | 96.5% | Fail |
| GPT-OSS 20B / checklist | 200/200 | 82.5% | 91.0% | Fail |
| GPT-OSS 120B / direct | 200/200 | 92.5% | 100.0% | Pass against rules |

The checklist configuration scored one percentage point higher on joint match than the few-shot configuration, with lower schema validity. Its descriptive grouped 95% interval spans **-4 to +6 percentage points**, so this study does not establish a reliable improvement.

The complete 120B configuration meets the aggregate policy, but still misses **7 of 50 adversarial cases**. The policy has no separate adversarial floor. Its pass therefore supports a specific recorded comparison, not a production-security approval.

The interrupted 20B/direct run retains its 92 attempts, including one provider error of unknown cause. Its remaining 108 cases were never sent or retried. Because the attempted prefix is not representative, the dashboard withholds complete-set scores and paired statistics.

[Raw run artifacts and summary](results/experiments/phase3-v1/) and the [experiment analysis](docs/results.md) contain the underlying evidence. List-price estimates are not bills; missing timing and usage remain unknown.

## How the release gate works

The default policy checks both absolute quality and regression against the selected baseline:

- At least **90% joint exact match** and **99% schema validity**
- No decline in either metric relative to the baseline
- Complete, compatible held-out evidence with at least **200 cases and 50 scenario groups**
- No provider errors that invalidate release evidence

The Python engine recomputes scores from raw outputs and checks dataset, task and case identity. Incomplete or incompatible runs fail closed. The dashboard lets you experiment with thresholds while keeping the recorded default verdicts intact.

[Gate commands and policy](docs/evaluation.md) document the checks, exit codes and grouped uncertainty calculation.

## System design

The CLI and dashboard share one Python evaluation engine. The browser asks the backend to compare recorded outputs; it does not maintain a separate scorer.

```mermaid
flowchart LR
    Cases[Versioned labeled cases] --> Engine[Python scoring and release gate]
    Runs[Recorded model outputs and errors] --> Engine
    Engine --> API[FastAPI]
    API --> UI[React dashboard]
    UI -->|Selected runs and policy thresholds| API
    API --> Engine
```

The implementation keeps the storage and serving requirements small:

| Component | Choice and purpose |
|---|---|
| Evaluation | Typed Python task contract, deterministic rules baseline, versioned prompts and strict output scoring |
| Recorded evidence | JSON artifacts with dataset and run hashes, configuration, per-case responses and available telemetry |
| API | FastAPI and Pydantic over the existing scorer and gate |
| Interface | React, TypeScript and Vite; bundled Manrope and IBM Plex Mono fonts |
| Local live inference | Fixed Groq adapter with bounded requests, timeouts and SQLite spending reservations |
| Delivery | Vercel for the public application; GitHub Actions for frontend and Python checks |

Immutable files suit the small recorded study. SQLite serves a different purpose: atomic, persistent reservations for optional local inference. The public deployment neither loads provider credentials nor creates a budget database.

[Architecture and request flow](docs/architecture.md) explain these boundaries. The [deployment guide](docs/deployment.md) covers the production entry point and publishing procedure.

## Run locally

Recorded views, offline evaluation and tests require no API key or GPU. Install Python 3.11 or later and Node.js 24.11.0; dependency installation requires network access. Production uses Python 3.12, and CI checks both Python versions.

Clone the repository and create a virtual environment:

```sh
git clone https://github.com/RenoX23/EvalGate-SLM.git
cd EvalGate-SLM
python -m venv .venv
```

Activate it with `.venv\Scripts\Activate.ps1` on PowerShell or `source .venv/bin/activate` on Linux/macOS. Install dependencies, build the UI and start the server:

```sh
python -m pip install -e ".[dev]"
npm --prefix web ci
npm --prefix web run build
python tools/serve_dashboard.py
```

Open **http://127.0.0.1:8000**. Subsequent runs need only the server command. Use `npm.cmd` on PowerShell if script execution policy blocks `npm`.

### Optional live playground

Set `GROQ_API_KEY` in the process environment or the ignored root `.env`, then enable the local playground:

```sh
python tools/serve_dashboard.py --live
```

A model request is sent only when you click **Run one live request**. Use synthetic messages. Custom inputs have no accuracy score without a reference answer, and live responses never update the recorded benchmark.

The server permits one concurrent request, at most 25 shared requests per UTC day, and $0.05 of conservative daily reservations. Reservations persist in `runtime/playground.sqlite3`; failures remain reserved, and requests are not retried. These limits are spending controls, not billing measurements. Paid inference stays disabled on the public deployment.

## Reproduce the evaluation

The saved experiment can be analyzed without credentials or new inference:

```sh
python tools/analyze_phase3.py
```

Run the deterministic baseline directly against the committed fixtures:

```sh
python -m evalgate baseline --dataset data/support-v1.jsonl
```

The [task contract](docs/task.md), [data card](data/README.md), [experiment plan](experiments/phase3-plan.json) and [interruption amendment](experiments/phase3-amendment-1.json) document the labels, splits and collection decisions.

## Verification

The release suite recorded **179 passing tests**. CI checks Python 3.11/3.12, lint, formatting, typing, package builds, installed-wheel commands and offline result reproduction. The frontend job checks lint, formatting, TypeScript and its production build.

Run the Python checks from the repository root:

```sh
python -m ruff check .
python -m ruff format --check .
python -m mypy
python -m pytest
python -m build
```

Run the frontend checks:

```sh
npm --prefix web run lint
npm --prefix web run format:check
npm --prefix web run build
```

Each implementation phase received an independent audit. The [release audit](docs/audits/phase-4.md) separates independent test and public HTTP checks from browser verification. [CI for the deployed implementation](https://github.com/RenoX23/EvalGate-SLM/actions/runs/46933593806) records the release checks.

## Scope and limitations

The project demonstrates a reproducible evaluation and release workflow, with explicit limits:

- **Synthetic evidence:** authored English support fixtures and a small noisy/Hinglish drift set; no production customer data or external annotation-agreement measurement
- **Correlated cases:** 200 held-out rows represent 50 scenario groups; the adversarial set repeats one attack suffix
- **One attempt per configuration and case:** the study does not measure repeated-generation variability or production generalization
- **Partial telemetry:** unknown usage, actual billing and time to first token remain unknown; adapter timings include pacing
- **Deferred experiments:** no fine-tuning or calibrated routing; 12 training and 12 validation examples do not support those claims credibly
- **Bounded release verification:** Chromium browser checks; no broad accessibility certification, production capacity benchmark or uptime SLA

Passing this project's aggregate policy does not establish production readiness. The saved failures and measurement gaps remain visible in the application and [results documentation](docs/results.md).
