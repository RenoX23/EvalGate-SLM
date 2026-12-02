# Architecture

EvalGate keeps the evaluation engine in Python. The browser presents recorded
evidence and asks that same engine to evaluate policy changes. It does not
maintain a second implementation of scoring or the release gate.

```mermaid
flowchart LR
  Data[Versioned synthetic cases] --> Engine[Python scoring and gate]
  Runs[Immutable recorded runs] --> Engine
  Runs --> API[Local FastAPI service]
  Data --> API
  Engine --> API
  API --> UI[React dashboard]
  UI -->|Policy settings| API
  UI -->|Explicit single-case request| Live[Live endpoint]
  Live --> Budget[SQLite daily reservation]
  Budget --> Provider[Fixed Groq adapter]
  Provider -->|One response| Live
  Live --> UI
```

## Recorded workflow

The CLI records model output, configuration, failures, timing and available usage.
Offline analysis validates saved runs against the dataset and produces the
published summary. The dashboard checks the dataset SHA-256 and each raw run
hash on startup, then loads outcomes using the existing run validator.

The study and case APIs expose allowlisted identifiers. Policy requests accept
only saved held-out runs and bounded numeric thresholds. Python compares the
same case IDs, checks complete coverage and calculates the grouped interval.
Incomplete evidence fails closed. An in-memory cache bounds repeated policy
work; it is not a persistent source of experiment evidence.

Recorded JSON files are sufficient here: the study is small, immutable and
reproducible. A database for these artifacts would add migrations and operational
work without improving the demonstrated workflow.

## Live diagnostic boundary

Live requests are disabled unless the local operator enables them. The browser
receives only configuration availability, never the provider credential. Loopback
Host checks and mutation-Origin validation protect the local browser boundary.
Models, prompts, input sizes, output tokens and request duration are bounded.

A SQLite transaction reserves daily capacity before the single provider request.
The process admits one live request at a time. Failed or uncertain dispatches
remain reserved; there is no automatic retry. The provider uses its fixed host
and sanitizes errors. A live result is returned to the current browser without
being added to the benchmark or written as a new evaluation artifact.

SQLite is used only for shared local spending reservations, where persistence
and atomic concurrent updates matter. Its counters are conservative limits,
not actual billing. Model responses and support messages are not stored there.

## Local serving and public deployment

Vite builds static assets; the Python process serves those assets and `/api`
from one origin. Development uses Vite's local proxy. No browser secrets,
remote database, task queue or GPU service is required.

Vercel hosts the Python 3.12 application and built frontend using `app.py`.
That entry point forces public-demo mode: no credential loading, SQLite writes
or provider requests, even if a live-enable environment variable is present.
The public Host allowlist contains the canonical domain and Vercel-provided
deployment domains; same-host HTTPS policy requests are accepted.

Public visitors can inspect the study and recompute policy on saved outputs.
Paid inference remains local-only. Public inference would require abuse controls
and durable shared budget storage; multiple worker processes would also need a
shared concurrency mechanism. Ephemeral serverless storage is not used as a
spending-control database.
