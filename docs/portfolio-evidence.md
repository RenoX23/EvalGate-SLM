# Portfolio evidence

These statements describe observed project results, not production impact.
Keep the synthetic-data qualifier when adapting them for a resume.

- Built and deployed an LLM evaluation dashboard with a Python release gate,
  enabling reviewers to inspect exact failures and test policy changes without
  sign-in across 200 synthetic held-out cases and 50 scenario groups.
- Compared two hosted model sizes and three prompt strategies across 788 real
  requests; measured 92.5% joint exact match for the complete 120B configuration
  versus 42.5% for rules on the same synthetic test set, while exposing seven
  adversarial failures and an interrupted smaller-model run.
- Verified the evaluation and serving workflow with 179 behavioral tests,
  TypeScript checks, Python lint/type checks, and CI on Python 3.11/3.12;
  prevented public paid inference through an explicit fail-closed deployment mode.

The 179-test count is the observed release suite. It is not a test-coverage
percentage. List-price estimates are not actual bills, and no production
savings, fine-tuning or calibrated routing results are claimed.
