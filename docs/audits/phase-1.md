# Phase 1: task, fixtures and baseline

Independent local audit: PASS. Reviewed implementation:
`f84811db02eb5904df54307d5200cfc2c379094d`.

## Scope and evidence

- Explicit six-label support-triage contract with order-reference extraction rules.
- 236 authored synthetic rows: 12 development, 12 validation, 200 held-out test and
  12 drift. Held-out rows represent 50 scenario groups, not 200 independent situations.
- Strict schema, duplicate IDs/JSON keys, scenario separation, reference grounding,
  task version and cross-split near-duplicate checks.
- Reproducible fixture rendering and checked-in baseline report with dataset and
  baseline-source SHA-256, denominators, per-slice and per-intent scores, and predictions.
- `python -m pytest`: 32 passed; Ruff lint and formatting passed; mypy passed.
- Isolated source/wheel build passed. Wheel-only isolated invocation reproduced
  the recorded 85/200 held-out joint matches.
- [Hosted CI](https://github.com/RenoX23/EvalGate-SLM/actions/runs/46875586103)
  passed installation, lint, format, types, tests, build, wheel install, help and
  baseline invocation on Linux for the reviewed implementation. Verified by the
  primary agent through the GitHub Actions jobs API.

## Independent review

The auditor reviewed code, annotations, split integrity, metrics, data provenance,
packaging and limitations. The first verdict was FAIL because arbitrary dataset
inputs were incorrectly described as synthetic. The runner now reports unknown
provenance; a modified external-file regression test covers this behavior. The
committed fixtures' origin is documented in their data card.

Re-audit: PASS, with 32 tests, Ruff lint and mypy independently rerun. Primary-agent
checks additionally cover formatting, builds, wheel invocation and hosted CI.

## Results and limits

The rules baseline achieved 42.5% intent/joint accuracy (85/200) and 100% reference
accuracy (200/200) on the synthetic held-out fixtures. It achieved 2/12 joint matches
on the synthetic drift set. These figures are pipeline checks, not estimates of
production performance. Negation, paraphrases and instruction overrides are known
weaknesses. No model candidate has been run and no API cost savings are claimed.

The repeated attack suffix and correlated variants limit coverage. The tiny
development and validation sets do not support fine-tuning or confidence calibration.
Similarity screening cannot establish semantic independence or replace human review.
The authoring and auditing agents do not constitute domain-expert annotation.
