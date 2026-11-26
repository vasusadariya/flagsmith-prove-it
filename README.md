# flagsmith-prove-it

An Agent Skill that takes a coding agent through a whole Flagsmith job:
**prove a change works with an A/B experiment, ship the winner safely, and remove the flag debt.**

Built for Toggle Wars (WeMakeDevs × Flagsmith), Track 04: Flagsmith Agent Skills.

> Status: work in progress (Day 1). Stages 1–2 work. Launch, watch, rollout and cleanup are next.

## The workflow

```
plan ──▶ preflight ──▶ launch ──▶ watch ──▶ rollout ──▶ cleanup ──▶ done
 GATE                   GATE                 GATE each    GATE
                                             prod step
```

The skill is a state machine stored in `.flagsmith/experiments/<name>.json`, so an experiment that runs
for days can be resumed in a new agent session with "continue".

## What makes it different
- **Pre-registered plan:** hypothesis, metrics and sample size are locked at launch.
- **Stats checks:** sample size, sample ratio mismatch, no-peeking rule, guardrail metric.
- **Production safety:** dry-run everywhere, rollback written before any change, human gates, staged rollout.
- **Token efficient:** scripts return compact JSON; details live in `references/` and load only when needed.
- **No flag debt:** finishes with a cleanup PR and an archived flag.

## Install
```bash
cp -r skills/flagsmith-prove-it ~/.claude/skills/        # Claude Code
# or for other agents, copy into their skills folder
```
Requires the Flagsmith CLI, git, jq, python3 and gh.

## Quick test (no Flagsmith needed)
```bash
S=skills/flagsmith-prove-it/scripts
python3 $S/stats.py size 0.30 0.10          # visitors per variant
python3 $S/stats.py srm 580,420 0.5,0.5     # broken split check
python3 $S/plan.py demo --flag new_checkout --metric checkout_click --baseline 0.3 --mde 0.1
python3 $S/state.py status demo
```

## License
MIT
