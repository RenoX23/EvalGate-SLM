# Phase 4: public observatory release

Independent release audit: **PASS**, with no outstanding conditions.

Production: **https://evalgate-slm.vercel.app**

Deployed implementation: `5bf89dd1407dc0b0c7c6e6c69a4667a07a20aa2f`.
Vercel deployment: `dpl_BmNGCCxHwKzx3smR6y8FbtpYRUxc`, reported READY.
Subsequent repository changes document the release and package its screenshots;
they do not change the deployed application code.

## Independent checks

The auditor independently ran 37 dashboard tests and checked the public
deployment through ordinary unauthenticated HTTP:

- Canonical homepage: HTTP 200, without sign-in.
- Health endpoint: healthy; public playground: disabled, public-demo mode,
  budget counters unknown.
- A valid public playground POST: HTTP 503; environment-file URL: HTTP 404.
- Complete 120B candidate: aggregate gate PASS at 92.5% joint exact match.
- Interrupted 20B candidate: gate FAIL, paired delta and interval withheld.

The predeployment audit initially failed because disabled mode fabricated zero
budget usage. The fix returns null, preserves existing reservations and has a
regression test. The independent re-audit passed before publication.

## Implementation and hosting verification

- Full local suite: **179 tests passed**, with one upstream Starlette/httpx
  test-client deprecation warning. Ruff lint/format and mypy passed; mypy now
  includes the production entry point.
- Frontend lint, formatting, TypeScript and production build: passed.
- [CI for deployed implementation 5bf89dd](https://github.com/RenoX23/EvalGate-SLM/actions/runs/46933593806):
  frontend, Python 3.11 and Python 3.12 jobs all passed, including isolated
  builds, installed-wheel CLI checks and byte-identical offline analysis.
- Vercel's remote build selected Python 3.12, installed dependencies, built the
  frontend from the lockfile and produced the application successfully.
- Source-upload inspection excluded environment files, CLI-generated local
  credentials, Python environments, browser profiles, runtime state and ignored
  planning documents. No provider key was added to the hosting project.
- An ordinary Python HTTP client independently of browser state observed the
  homepage, health, playground and study endpoints return 200, and `/.env` 404.

## Public browser checks by the implementing agent

- Overview rendered the saved scores, coverage, release decision and drift table.
- Both themes rendered; actual deployed screenshots are in `docs/screenshots/`.
- A real comparison POST produced the saved +1-point joint delta and descriptive
  -4 to +6 point grouped interval.
- Case filters returned seven 120B adversarial failures. The inspector showed
  canonical input, expected/recorded output, failure categories and evidence;
  Escape dismissed it.
- Policy evaluation passed the complete 120B candidate. Editing thresholds hid
  the stale result; reset restored the defaults.
- Public playground showed its local-only explanation and disabled run button.
- At 390x844, the public playground fit the viewport; the mobile menu opened
  and closed after selecting Compare. The comparison page's document width was
  375px within the 390px viewport, with table scrolling kept inside its panel.
- Browser error collection was empty. No paid model inference was sent.

The independent auditor did not repeat these browser interactions. Their own
public HTTP checks and test execution are listed separately above.

## Remaining limits

The public demo performs experiments on saved outputs. Paid single-case
inference remains local-only; the production entry point cannot enable it via
environment settings and does not initialize a budget database or read keys.
Public inference would require a separate abuse-control and durable-budget design.

The single synthetic study is not production accuracy or security evidence.
Seven adversarial cases still fail for the passing aggregate candidate.
Fine-tuning, calibrated routing, actual billing and production savings were not
demonstrated. Missing telemetry remains unknown.

Browser QA used Chromium; broad cross-browser and assistive-technology coverage
are not claimed. Gate export triggers a download, but the downloaded file was
not independently inspected. Serverless cold-start duration, capacity and uptime
have no benchmark or SLA. Publishing uses the documented CLI procedure; pushed
commits run CI but do not automatically deploy.
