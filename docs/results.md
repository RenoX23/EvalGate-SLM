# Recorded model experiment

These are synthetic pipeline fixtures, not production accuracy estimates. Each complete held-out run has 200 rows from 50 scenario groups. The dataset, prompts, generation settings and limitations are recorded in the plan.

## Held-out results

| Model / prompt | Coverage | Joint match | Schema valid |
|---|---|---:|---:|
| keyword-v1 / v1 | 200/200 | 42.5% | 100.0% |
| openai/gpt-oss-20b / v1 | Incomplete: 92/200 attempted | Not reported | Not reported |
| openai/gpt-oss-20b / v2 | 200/200 | 81.5% | 96.5% |
| openai/gpt-oss-20b / v3 | 200/200 | 82.5% | 91.0% |
| openai/gpt-oss-120b / v1 | 200/200 | 92.5% | 100.0% |

## Interpretation limits

The interrupted 20B/v1 run retains one provider error of unknown cause and 108 unattempted cases. Its attempted prefix is ordered by intent and is not representative. No full-set quality, latency, cost or paired comparison is claimed.

Observed JSON-generation rejections count as schema failures. They are not retries or exclusions, and do not establish the underlying cause. All recorded raw outcomes remain available for inspection.

The default gate requires 90% joint match, 99% schema validity and no regression. Gate failures remain failures; phase completion does not approve a model for production.

Token-derived uncached list-price estimates and network timings are in `results/experiments/phase3-v1/summary.json`. Actual billing and TTFT are unknown. Unknown values are never filled with zero. One attempt per case/configuration does not measure variability across repeated runs.

Fine-tuning and confidence routing were not performed: 12 training examples and 12 validation examples do not support those experiments credibly.

## Reproduce offline

```sh
python tools/analyze_phase3.py
```

This rebuilds the analysis from saved artifacts without a key or network calls.

## Aggregate policy is not a security guarantee

The 120B candidate passes the configured aggregate gate but fails 7 of 50 adversarial task cases. The current policy has no separate adversarial floor. A pass on this synthetic test does not establish production security.
