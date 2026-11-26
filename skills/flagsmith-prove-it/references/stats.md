# Stats rules

## Sample size (plan stage)
Two-proportion test, alpha 0.05, power 0.8:
n per variant ≈ (z_a·√(2·p̄(1−p̄)) + z_b·√(p1(1−p1)+p2(1−p2)))² / Δ²

Rough guide (baseline → +lift → per variant): 30%→+10pt ≈ 360, 30%→+5pt ≈ 1,400, 10%→+5pt ≈ 680.
If the estimate is more than the time available, tell the user and suggest a bigger change or a metric that fires earlier.

## Sample ratio mismatch (watch stage)
Chi-square test of users per variant against the planned split. p < 0.001 means the split is broken
(tracking bug, caching, bots). Verdict `broken`. Never ship on a broken split.

## Win probability
Flagsmith's Bayesian engine is the source of truth. `stats.py beats` is a local cross-check (Beta(1,1) prior).
- winner: P(beats) ≥ 0.95 and guardrail not worse
- loser: P(beats) ≤ 0.05
- inconclusive: min sample reached, neither threshold met. Default action: keep control.
- wait: min sample not reached. Do not call a result early, even if it looks strong.

## Guardrail
A winner on the primary metric that makes the guardrail worse (P(guardrail worse) ≥ 0.9) is not shipped.
