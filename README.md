# flagsmith-prove-it

An Agent Skill that takes a coding agent through a whole Flagsmith job:
**prove a change works with an A/B experiment, ship the winner safely, and remove the flag debt.**

Built for Toggle Wars (WeMakeDevs × Flagsmith), Track 04: Flagsmith Agent Skills.

> Status: Day 1. All 6 stages are built and tested against a mock CLI. Next: a live run on Flagsmith Cloud.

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

## Demo traffic
`demo/simulate.py` sends simulated users (exposure + conversion events) so an experiment has data to analyse:
```bash
FLAGSMITH_ENVIRONMENT=<client key> python3 demo/simulate.py --flag new_checkout \
  --event checkout_click --users 900 --rate control=0.30 --rate treatment=0.40
```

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
