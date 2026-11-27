---
name: flagsmith-prove-it
description: Proves a code change works with a Flagsmith A/B experiment, then ships the winner in safe steps and removes the flag debt, all with the Flagsmith CLI. Use when the user wants to A/B test, experiment on, validate, roll out or ship a feature behind a Flagsmith flag, or asks "is this change better?", "prove it works" or "ship the winner".
license: MIT
compatibility: Needs the Flagsmith CLI logged in and `flagsmith init` in the repo, plus git, python3 and gh. Agent sandboxes must allow network and keychain access.
metadata:
  author: vasusadariya
  version: "1.0.0"
---

# Flagsmith Prove It

A state machine from "is it better?" to "winner shipped, flag removed". `$S` = the `scripts/` folder next to
this file. Run scripts from the repo root; each prints one JSON line. Read only that.

## Rules
1. Before every reply, run `python3 $S/state.py status <name>` and do its `next`. Never answer from chat history.
2. Use the scripts, not raw `flagsmith` calls (unless the user asks to debug). Never paste raw API output.
3. GATE = show the dry run or plan, end your turn, ask. Only after the user's yes in a NEW message:
   `python3 $S/state.py approve <name> <gate> --user-said "<their exact reply>"` (plan, launch, rollout, pr, archive).
   "continue" is not a yes. Each rollout step needs its own yes.
4. `"prod": true` → the user must type the environment name; pass `--confirm-env <name>`.
5. The plan is locked at launch. On any failure: show `error`/`fix`, offer the `rollback` script, stop.

## Stages
1. **plan** (GATE): read `git diff --stat` + only needed files. Hypothesis: "Changing X raises <metric> because Y".
   `python3 $S/plan.py <name> --flag F --metric EVENT [--guardrail EVENT --guardrail-direction down] --baseline 0.3 --mde 0.1 --hypothesis "..."`
2. **preflight**: `python3 $S/preflight.py <name>`. On `ok:false` tell the user the `fix`.
3. **launch** (GATE): `python3 $S/launch.py <name> --dry-run`, ask, approve, run without `--dry-run`.
   Then wrap the code path in the flag if it is not already ([references/sdk.md](references/sdk.md)).
4. **watch**: `python3 $S/watch.py <name>` → `wait` (report progress only) · `broken` (offer rollback) ·
   `winner` / `loser` / `inconclusive` (explain plainly, ask to ship the `decision`). [references/stats.md](references/stats.md)
5. **rollout** (GATE per step): approve, then `python3 $S/rollout.py <name> [--health-cmd "..."]`. Treatment 50→75→100%.
6. **cleanup** (GATE): `python3 $S/cleanup.py <name> refs` → edit code: keep the shipped branch, delete the other and
   the flag check (docs may keep the name) → show the diff, ask → `cleanup.py <name> pr`.
   After the PR merges and is pulled: ask, approve `archive`, `cleanup.py <name> archive`.

Reply in at most 5 lines per stage: what happened, key numbers, next step, what needs a yes.
More: [references/safety.md](references/safety.md) · [references/experiment-api.md](references/experiment-api.md)
