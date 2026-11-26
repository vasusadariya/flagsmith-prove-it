---
name: flagsmith-prove-it
description: Proves a code change works with a Flagsmith A/B experiment, then ships the winner safely and removes the flag debt. Use when the user wants to test, A/B test, experiment on, validate, roll out, or ship a feature behind a Flagsmith flag, or asks "is this change better?", "prove it works", or "ship the winner".
license: MIT
compatibility: Requires the Flagsmith CLI (flagsmith), git, jq, python3, and gh for the cleanup PR. Needs network access to Flagsmith.
metadata:
  author: vasusadariya
  version: "0.1.0"
---

# Flagsmith Prove It

Take one code change from "is it better?" to "winner shipped, flag removed".
The job runs as a state machine. Each time you are invoked, read the state and do ONLY the next stage.

## Golden rules

1. Always start with `python3 scripts/state.py status <name>`. Never guess the stage.
2. Run scripts, not raw CLI calls. Scripts return small JSON; read only that.
3. Every script that changes Flagsmith runs with `--dry-run` first. Show the user the planned commands.
4. Stop and ask the user before every stage marked GATE. Never treat silence as yes.
5. Environment names containing `prod` need the user to type the environment name to confirm.
6. Never change the locked plan (hypothesis, metrics, sample size) after launch.
7. If any check fails, stop, run the printed rollback, and log it. Do not improvise.

## Stages

| # | Stage | Command | Gate |
|---|---|---|---|
| 1 | plan | `python3 scripts/plan.py <name> --flag <flag> --metric <event> --guardrail <event> --baseline <rate> --mde <lift>` | GATE: approve plan |
| 2 | preflight | `bash scripts/preflight.sh <name>` | none |
| 3 | launch | `bash scripts/launch.sh <name> [--dry-run]` | GATE: approve launch |
| 4 | watch | `python3 scripts/watch.py <name>` | none |
| 5 | rollout | `bash scripts/rollout.sh <name> <variant> [--dry-run]` | GATE: approve each step |
| 6 | cleanup | `bash scripts/cleanup.sh <name> <variant> [--dry-run]` | GATE: approve PR |

### 1. plan
Read the diff (`git diff --stat`, then only the changed files you need). Write a one-line hypothesis:
"Changing X will raise <metric> because Y." Ask the user for baseline rate and smallest lift worth detecting if unknown.
`plan.py` computes the sample size and locks the plan. Show the user the plan JSON. GATE.

### 2. preflight
Checks CLI, auth, project, environment, flag existence and tools. On failure, show the `fix` field and stop.

### 3. launch
Creates the multivariate flag and variants, then the experiment. Writes `rollback.sh` BEFORE any change.
Wrap the code path in the flag (see [references/sdk.md](references/sdk.md)). Show the dry-run, GATE, then run without `--dry-run`.

### 4. watch
Returns one verdict: `wait`, `winner`, `loser`, `inconclusive`, or `broken`.
- `broken` (sample ratio mismatch or no events): stop, explain, offer rollback.
- `wait`: tell the user the sample collected vs needed. Do nothing else.
- `winner`/`loser`/`inconclusive`: explain in plain words, then move to rollout with the chosen variant.
Stats details: [references/stats.md](references/stats.md).

### 5. rollout
Ships the chosen variant in steps (10%, 50%, 100%) with a health check between steps.
On a failed check it rolls back automatically. GATE before each production step.

### 6. cleanup
Removes the losing code path and flag checks, opens a PR with `gh`, archives the flag, writes the report.
Show the PR diff summary. GATE before opening the PR.

## Output to the user

After each stage, reply in at most 5 lines: stage done, key numbers, next step, what needs their yes.
Record the token count of the stage with `python3 scripts/state.py tokens <name> <stage> <count>` when known.

## References (load only when needed)
- [references/safety.md](references/safety.md): gates, production rules, rollback
- [references/stats.md](references/stats.md): sample size, SRM, win probability
- [references/experiment-api.md](references/experiment-api.md): experiment endpoints used via `flagsmith api`
- [references/sdk.md](references/sdk.md): wrapping code and tracking events
