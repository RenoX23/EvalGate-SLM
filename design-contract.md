# Dashboard design contract

Target: a local-first evaluation workbench for engineers and portfolio reviewers.

| Evidence | Confidence | Decision |
|---|---|---|
| User supplied a light Strata monitoring screenshot | Provided/observed | Quiet sidebar, teal accents, clear metrics and dominant charts |
| User requested high-fidelity interactivity and night mode | Provided | Five working screens and persistent light/dark themes |
| Recorded experiments and gate exist in Python | Verified source | Reuse scoring/gating; do not invent replacement calculations |
| User will review locally before hosting | Provided | Local preview only; deployment remains deferred |
| Desktop-first workflow with mobile access | Inferred | Responsive shell and accessible tables/drawers |

| Keep | Change | Do not copy |
|---|---|---|
| Density, thin borders, typography hierarchy, restrained color | Support-triage evidence, comparisons, policy controls and real failures | Strata logo/name, operational traffic, uptime and incident timeline |

Direction: a calm technical workspace with one consistent navigation system,
large readable numbers, aligned tables and explanatory charts. Teal identifies
selection and evidence; amber and red communicate actual uncertainty or failure.
Both themes must feel designed and keep equivalent information and contrast.

Risks: small synthetic dataset, incomplete run, unknown costs/timing, public API
spending and potential confusion between policy simulations and saved verdicts.
Address these with visible provenance, explicit missing values, immutable saved
results and server-enforced limits. Hosting architecture is not selected yet.

Quality gate: all five views work; data matches artifacts; keyboard/focus states,
responsive layouts and both themes are checked in a browser; policy changes reuse
Python logic; no browser credential exposure; auditor approves before handoff.
