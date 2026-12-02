# Phase 2: evaluation runner and release gate

Independent local audit: PASS. Reviewed implementation:
`a15840acfed9d0ae00ba8418b0d8776b968e5097`.

## Deliverable

Three versioned prompts, a label-free provider interface, offline rules/replay
adapters, strict raw-output scoring, exclusive-write run artifacts and a paired
held-out regression gate. No runtime dependency was added.

## Verification

- `python -m pytest`: 99 passed.
- Ruff lint and formatting checks passed; mypy passed for 13 source files.
- Isolated source archive and wheel builds succeeded.
- The installed wheel, with isolated Python import mode, rejected the real rules
  run under default policy (exit 1) and passed the explicit 40% mechanics floor
  (exit 0), marking the policy relaxed. It scored all 200 cases across 50 groups.
- CLI tests verify invalid input/configuration exits 2, no-overwrite behavior,
  exact threshold boundaries, missing/duplicate cases, malformed output, provider
  errors, sample minimums and grouped comparison reproducibility.
- [Hosted CI](https://github.com/RenoX23/EvalGate-SLM/actions/runs/46877997334)
  completed successfully for the reviewed revision: installation, lint, formatting,
  types, all tests, build, wheel installation and installed CLI/gate checks on Linux.
  The primary agent verified this through the GitHub API.

## Independent review and corrections

The first audit failed on two findings: adversarial schema/provider failures were
missing from the adversarial failure count, and an arbitrarily small dataset could
pass. Both were fixed with tests. The default policy now requires 200 rows and
50 scenario groups; any relaxed policy and replay evidence are explicitly marked.
Re-audit PASS included independent execution of all 99 tests, Ruff lint and mypy.

## Evidence boundaries

The keyword model still achieves 42.5% held-out joint accuracy and fails the
default 90% floor. Running different prompts against deterministic rules does not
establish a prompt improvement. Replay tests are controlled offline fixtures,
not model benchmarks. Unknown token usage, TTFT and cost remain null; measured
adapter wall time is not production model latency.

The future network adapter must enforce outbound timeouts and cost controls. The
synchronous runner can mark an overdue return but cannot interrupt a blocked
adapter. Run artifacts support reproducibility without authenticating execution.
Grouped bootstrap intervals are descriptive and do not establish production safety.
Live provider comparisons, fine-tuning, routing and deployment are not verified.
