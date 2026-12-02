# Phase 4: local dashboard milestone

Independent local milestone audit: **PASS** after material findings were fixed.
This is not the full Phase 4 release verdict: public hosting and the user's
local design review remain deferred. Reviewed implementation: `1fba6f7`, with
the subsequently reviewed narrow-screen filter correction in `d1abb36`.

## Working surface

Five connected views expose the recorded study, paired comparisons, individual
cases, configurable release policies and an optional single-case playground.
Both themes use locally bundled fonts. Production frontend assets and the API
share one loopback server; no deployment or external publication was performed.

The API verifies dataset and artifact hashes, accepts saved identifiers rather
than file paths, and reuses the Python release gate. Interrupted runs retain
their attempted/unattempted distinction and have no complete-set score.
Recorded latency, token usage and list-price estimates preserve unknowns;
adapter pacing, actual-billing uncertainty and separate drift fixtures are
explained in the interface.

## Audit findings and resolution

The initial independent verdict was FAIL for two material omissions:

1. Loopback binding alone did not defend the live endpoint against hostile
   browser origins or DNS rebinding. Host and mutation-Origin checks now reject
   foreign requests before provider construction or spending reservation.
2. The UI omitted recorded latency, usage, cost and drift comparisons. These
   now appear alongside their measurement basis and limitations.

The auditor independently reran all 35 dashboard tests and returned PASS.
The auditor also reviewed the final mobile CSS changes and retained PASS.
Browser verification below was performed by the implementing agent, not the
independent auditor.

## Verification

- `python -m pytest -q`: **177 passed**, including 35 dashboard cases.
- `python -m ruff check .`, `python -m ruff format --check .`, and
  `python -m mypy`: passed.
- `python -m build`: isolated source archive and wheel builds passed. The
  source archive includes frontend sources and its dependency lockfile.
- Frontend lint, formatting, TypeScript and production build: passed.
- Hosted [CI for implementation revision 1fba6f7](https://github.com/RenoX23/EvalGate-SLM/actions/runs/46932387929):
  both frontend and Python jobs passed, including clean npm installation,
  wheel installation, CLI smoke checks and offline results regeneration.
- Hosted [CI for final layout revision d1abb36](https://github.com/RenoX23/EvalGate-SLM/actions/runs/46932592402):
  both jobs passed. Subsequent changes only document this evidence and architecture.
- Browser checks at 1586x1000 and 390x844: light/dark rendering, preference after
  reload, mobile menu, run selection, paired comparison, case-pair dialog and
  Escape dismissal, seven adversarial failures, policy evaluation, threshold
  edits hiding stale verdicts, reset, sample loading and prompt inspection.
- The recorded 20B comparison displayed 15 improvements, 13 regressions and
  the descriptive -4 to +6 percentage-point grouped interval.
- A mobile filter overflow found during verification was fixed in `d1abb36`:
  document width became 375px within a 390px viewport. Evidence tables scroll
  inside their panels. Closed mobile navigation leaves the accessibility tree.
- Browser error collection was empty. Screenshots remain ignored local artifacts.
- The local server's health endpoint responded successfully after restart with
  the final backend. Its playground budget still showed **zero requests used**:
  UI verification did not send paid inference. Provider paths were tested using
  controlled fake responses; Phase 3 contains the real provider evidence.
- Git ignores the root environment, planning/instruction documents, runtime
  database, browser profile, build outputs and node modules.

## Limits and next gate

The test client emits one upstream Starlette/httpx deprecation warning; its
current behavior is covered and passing. Browser coverage is Chromium only;
this is not a complete assistive-technology or cross-browser certification.
The gate-report export control exists, but a downloaded file was not independently
inspected during this milestone.

Live inference requires explicit local enablement and the server-side key. A
SQLite transaction reserves a shared maximum of 25 requests and $0.05 per UTC
day before dispatch; failures stay reserved and requests are not retried. This
single-process local design is not a public authentication or abuse-control
design. Public live access, persistent hosting storage and deployment behavior
need a separate review.

Next: user reviews the local application. Only after that review should hosting,
public end-to-end checks, final screenshots and the full release audit proceed.
