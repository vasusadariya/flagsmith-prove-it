---
name: flagsmith-prove-it
description: Proves a code change works with a Flagsmith A/B experiment, then ships the winner in safe steps and removes the flag debt, all with the Flagsmith CLI. Use when the user wants to A/B test, experiment on, validate, roll out or ship a feature behind a Flagsmith flag, or asks "is this change better?", "prove it works" or "ship the winner".
license: MIT
compatibility: Requires the Flagsmith CLI (flagsmith) logged in and bound with `flagsmith init`, plus git, python3, and gh for the cleanup PR.
metadata:
  author: vasusadariya
  version: "0.3.0"
---

# Flagsmith Prove It

Take one code change from "is it better?" to "winner shipped, flag removed".
It is a state machine: on every invocation read the state and do ONLY the next stage.
Scripts live in `scripts/` next to this file. Run them from the user's repo root as
`python3 <this skill's folder>/scripts/<script>.py` (below, `$S` = that scripts folder). Each prints one line of JSON. Read only that.

## Rules
1. Before EVERY reply about the experiment, run `python3 $S/state.py status <name>` and follow its `next`.
   The state file is the only truth: never answer from earlier messages in the chat, they go stale.
2. Use the scripts, not raw `flagsmith` calls, and don't paste raw API responses into the chat.
   Exception: if the user explicitly asks to debug, read-only commands they name are fine.
3. Anything that changes Flagsmith: run with `--dry-run` first, show the user `would_run`, wait for yes.
4. GATE = end your turn and ask the user. Silence is not yes. The scripts enforce gates: after the user says yes
   in a NEW message, record it with `python3 $S/state.py approve <name> <gate> --user-said "<their exact reply>"`
   (gates: plan, launch, rollout, pr, archive). Never approve in the turn you asked. "continue", "go on" or "ok next"
   is NOT approval: ask the specific gate question. Each rollout step needs its own yes.
5. If the result has `"prod": true`, the user must type the environment name; pass it as `--confirm-env`.
6. The plan is locked at launch. Never change the metric, split or sample size afterwards.
7. On any failure: show `error`/`fix`, offer the `rollback` script, stop. Do not improvise fixes on production.

## Stages
1. **plan** (GATE). Read `git diff --stat` and only the files you need. Write a one-line hypothesis:
   "Changing X will raise <metric> because Y." Ask for the baseline rate and the smallest lift worth detecting if unknown.
   `python3 $S/plan.py <name> --flag <flag> --metric <event> [--guardrail <event> --guardrail-direction down] --baseline 0.3 --mde 0.05 --hypothesis "..." [--daily <visitors/day>]`
   Show `min_per_variant` and `est_days`. If it is too long, suggest a bigger change or an earlier metric. GATE.
2. **preflight**. `python3 $S/preflight.py <name>`. On `ok:false`, tell the user the `fix` and stop.
3. **launch** (GATE). `python3 $S/launch.py <name> --dry-run`, show `would_run`, end your turn and ask. After yes: approve, then run without `--dry-run`.
   It writes the rollback script before any change. Then wrap the code path in the flag ([references/sdk.md](references/sdk.md)).
4. **watch**. `python3 $S/watch.py <name>`. One verdict:
   `wait` (say how much sample is in, do nothing else) · `broken` (split mismatch: explain, offer rollback) ·
   `winner` / `loser` / `inconclusive` (explain in plain words; the state moves to rollout). Details: [references/stats.md](references/stats.md).
5. **rollout** (GATE every step). `python3 $S/rollout.py <name> [--health-cmd "<check>"]`, once per approved step.
   Treatment: 50% → 75% → 100%. Control: one step. A failed health check rolls back automatically.
6. **cleanup** (GATE). `python3 $S/cleanup.py <name> refs`, edit each ref (keep the shipped branch, delete the other
   and the flag check), then `python3 $S/cleanup.py <name> pr`. After the PR merges: `python3 $S/cleanup.py <name> archive` (it refuses while code still reads the flag).

## Replies
At most 5 lines per stage: what happened, the key numbers, what is next, what needs the user's yes.
When the token count for a stage is known, record it: `python3 $S/state.py tokens <name> <stage> <count>`.

## References (load only when needed)
- [references/safety.md](references/safety.md): gates, production, rollback
- [references/stats.md](references/stats.md): sample size, split check, verdicts
- [references/experiment-api.md](references/experiment-api.md): endpoints behind the scripts
- [references/sdk.md](references/sdk.md): wrapping code, tracking events
