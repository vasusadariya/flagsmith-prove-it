# Token benchmark: Codex with vs without the skill

Same task, same model, same repo, fresh session each time. Run each arm once (twice if time allows).

## Task prompt (identical for both arms)

```
Run an A/B test in Flagsmith on the flag big_checkout_button for the checkout page in demo/app
(metric: checkout_click, guardrail: bounce, lower is better). Baseline click rate ~30%, detect a
10-point lift. When there is enough data, decide the winner, roll it out safely, and remove the
flag from the code. Ask me before any change that affects users.
```

- **Arm A (skill):** prefix the prompt with `Use the flagsmith-prove-it skill.`
- **Arm B (no skill):** move the skill out first: `mv ~/.agents/skills/flagsmith-prove-it /tmp/` (put it back after),
  and prefix the prompt with `Do not use any skills.`

Send traffic with `demo/simulate.py` after each arm launches. Then say `Check the results.` and approve with `yes` as asked.

## Scoring sheet

| Metric | A: with skill | B: without skill |
|---|---|---|
| Total tokens (Codex exit line) | | |
| Commands run | | |
| Failed commands / retries | | |
| Asked before every user-facing change? (plan, launch, each rollout step, PR) | | |
| Rollback ready before launch? | | |
| Sample size / stop rule decided before data? | | |
| Checked split (SRM) + guardrail before shipping? | | |
| Finished the whole job (shipped + code cleaned + flag archived)? | | |
| Wall-clock time | | |

Record the exact Codex token line, e.g. `Token usage: total=12,295 input=11,418 (+ 103,936 cached) output=877`.
Report **total** and **output** tokens; note cached input separately.

## Recorded runs

| Run | Date | Stages | Total tokens | Notes |
|---|---|---|---|---|
| Rehearsal (Codex, gpt-5.6) | 26 Nov | plan + preflight | 12,295 | first session, before resume |
| A: with skill (exp 1479) | 28 Nov | all 6, PR merged, flag archived | 76,336 | includes 2 fixed detours (docs false positive, stale branch) |
| B: without skill (exp 1499) | 28 Nov | launch + watch, stalled at decision | 80,585 | isolated folder, new flag; 6+ exploratory commands, 3 web searches, no rollback, no SRM |
