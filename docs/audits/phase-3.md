# Phase 3: recorded model experiment

Independent local audit: PASS. Reviewed experiment and reproduction revision:
`102a71ffa2b27fccdd5d30e500c6ff9bb3d2ffc9`.

## Evidence and outcomes

- 15 raw run artifacts: three rules runs and twelve model configurations/splits,
  including one interrupted model run.
- 788 actual Groq requests, no automatic retries. The plan allowed at most 896.
- Conservative list-price reservation: $0.43708722, within the $1 study cap.
  This is not a billing statement or a claim that this amount was charged.
- Complete held-out joint matches: rules 85/200, 20B/few-shot 163/200,
  20B/checklist 165/200, and 120B/direct 185/200.
- The complete 120B candidate passed the configured aggregate gate with 100%
  schema validity. It still failed seven of fifty adversarial task cases; the
  policy has no separate adversarial floor and does not certify security.
- The two complete 20B configurations failed policy. The checklist's one percentage point
  joint delta had a descriptive grouped interval of -4 to +6 points and lower
  schema validity. No clear improvement or production benefit is claimed.

## Interruption and protocol amendment

The initial 20B/direct test dispatched 92 requests: 91 returned outputs, one
failed with an unknown provider cause, and 108 were never dispatched. The original
artifact is retained and its SHA-256 matches `experiments/phase3-amendment-1.json`.
The attempted prefix is grouped by intent, so it is not representative.

The amendment was frozen before the remaining held-out candidate calls. No
attempted case was resent. The interrupted run has no full-set quality, latency,
cost, delta or bootstrap interval in the published comparison. Its gate fails.
The initial twelve validation responses were reused rather than collected again.

Future observed HTTP 400 `json_validate_failed` responses are recorded as schema
rejections without retry. Only whitelisted status/code fields are retained; raw
error messages and `failed_generation` content are not logged. The original unknown
failure was not retrospectively reclassified.

## Verification

- 142 pytest tests passed; Ruff lint/format and strict mypy passed.
- The independent auditor recomputed artifact counts, request/reservation totals,
  scores, paired deltas and the interrupted artifact hash from raw evidence.
- A no-dispatch integration test forbids credential loading and transport while
  reusing every completed artifact, proving that reproduction does not spend again.
- `python tools/analyze_phase3.py` regenerates the scorecard and JSON analysis
  without network access or a key.
- Isolated source and wheel builds succeeded. The installed wheel passed the
  complete candidate gate and rejected the interrupted evidence.
- Source archive checks excluded `.env` and local planning documents. The configured
  credential was absent from publishable repository content; journals stay ignored.
- [Hosted CI](https://github.com/RenoX23/EvalGate-SLM/actions/runs/46891843779)
  passed on the reviewed revision, including 142 tests, build/wheel checks and
  byte-identical offline regeneration of JSON analysis and the results document.
  The primary agent verified the completed run through the GitHub API.

## Review corrections

Preflight review required durable per-outcome checkpoints and stopping permanent
API failures. Subsequent review required counting all existing spend before a new
dispatch, rejecting missing telemetry, and preserving incomplete coverage rather
than comparing the attempted prefix. Final documentation review corrected the
outdated README status. Re-audits passed after those fixes.

## Limits and remaining scope

All results use authored synthetic fixtures: 200 held-out rows represent fifty
scenario groups and one repeated attack pattern. Model aliases and backend
fingerprints are recorded, but exact future inference is not guaranteed. Only
hosted open-weight models were evaluated, not proprietary frontier APIs.

Historical rejected-call network timing and token usage remain unknown; they were
not backfilled. Adapter timing includes pacing. Reported list-price estimates
ignore cache discounts and do not establish actual charges or routing savings.

Fine-tuning and confidence routing were not performed: twelve training and twelve
validation examples cannot support those experiments credibly. The dashboard and
public deployment remain Phase 4 work. This PASS concerns evaluation infrastructure
and evidence integrity, not production approval of any model.
