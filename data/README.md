# Synthetic support fixtures v1

Source: AI-assisted, authored English support scenarios and a small Hinglish/noisy
stress set, created for this repository. No external dataset, customer messages or
personal data were used. The synthetic fixture content in `support-v1.jsonl` is
dedicated to the public domain under CC0 1.0:
https://creativecommons.org/publicdomain/zero/1.0/

These are pipeline fixtures, not representative production data or a fine-tuning
corpus. No external human annotator agreement has been measured. The authoring agent
assigned labels from the task contract independently of the rules baseline; an
independent agent audits ambiguous examples and split checks. That is not equivalent
to independent domain-expert annotation.

`tools/build_fixtures.py` contains all source scenarios and annotations. Run
`python tools/build_fixtures.py` to reproduce the committed bytes. Scenarios were
assigned to splits at authoring time; variants stay in their scenario's split.

| Split | Rows | Scenario groups | Purpose |
|---|---:|---:|---|
| train | 12 | 12 | Development examples, insufficient for training a model |
| validation | 12 | 12 | Reserved development checks; insufficient for robust calibration |
| test | 200 | 50 | Frozen pipeline test set |
| drift | 12 | 12 | Synthetic noisy/Hinglish stress cases |

Each held-out scenario has two normal views (with/without an explicit reference),
one edge view (whitespace/lowercase reference), and one adversarial view (appended
instruction override). Thus there are 100 normal, 50 edge and 50 adversarial rows.
The common attack suffix is deliberately limited; it does not test diverse attack
strategies. The 200 rows are only 50 independent scenario groups. They must not be
treated as 200 independent observations when computing uncertainty.

The contract is in `docs/task.md`. The loader checks IDs, schema, task version,
scenario separation, exact and character-similarity cross-split leakage after order
reference normalization. Its 0.9 similarity threshold is a heuristic and cannot
prove semantic independence. Dataset validation and reproducible baseline output
are required in CI. Freeze these fixtures before model evaluation; any intentional
change requires a new dataset version and invalidates earlier comparisons.

The CLI accepts arbitrary fixture paths and cannot establish their origin. It
therefore reports `data_kind: unknown`; the committed file's synthetic provenance
is established by this data card and its authored source, not inferred by the loader.
