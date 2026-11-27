# flagsmith-prove-it

**An Agent Skill that takes a coding agent through a whole Flagsmith job:**
prove a change works with an A/B experiment, ship the winner in safe steps, then delete the flag debt.

One prompt to your agent (*"prove the big checkout button is better, then ship it"*) runs the whole lifecycle,
and a human approves every change that touches users.

Built for Toggle Wars (WeMakeDevs × Flagsmith) · Track 04: Flagsmith Agent Skills.

```
 plan ─▶ preflight ─▶ launch ─▶ watch ─▶ rollout ─▶ cleanup ─▶ done
 GATE                 GATE                GATE        GATE
 lock hypothesis      rollback written    50→75→100%  PR removes dead code
 + sample size        before any change   health check, archive flag
                                          auto-rollback
```

## Real run (Flagsmith Cloud, 26 Nov 2026)

| | control | treatment |
|---|---|---|
| Users | 432 | 468 |
| Click rate | 27.1% | **41.7%** |

Flagsmith's Bayesian engine: **99.99% chance treatment wins**, lift +54% (95% CI +25% to +83%).
Guardrail (bounce) unchanged. Planned sample (356 per variant) reached, so the skill called the winner,
then shipped it 75% → 100% and completed experiment 603 with `rollout_decision: variant`.

## Why it is different

- **The whole job, not one command.** Six stages, one state machine (`.flagsmith/experiments/<name>.json`).
  Experiments run for days; a new agent session continues where the last one stopped.
- **Statistically honest.** Sample size computed up front; hypothesis, metrics and stop rule **locked at launch**;
  no early calls; sample-ratio-mismatch check (Flagsmith's, with a local fallback); guardrail metric;
  local Bayesian cross-check of Flagsmith's result.
- **Safe around production.** `--dry-run` on every change, rollback script written *before* the first change,
  human gates, typed environment name for anything called prod, staged rollout that never flips users back,
  automatic rollback when a health check fails.
- **Token efficient.** The agent never sees raw API responses: each script returns one line of JSON.
  `SKILL.md` stays short; details live in `references/` and load only when needed.
- **No flag debt.** Cleanup lists every line that still reads the flag, opens the PR with an experiment report,
  and refuses to archive the flag while code still uses it.
- **Creative use of the CLI.** The CLI has no experiment commands, so the skill drives Flagsmith's experiment API
  through `flagsmith api` (same credentials), and uses `flagsmith eval --test` as the rollout health check.

## Install

Requires the [Flagsmith CLI](https://docs.flagsmith.com/integrating-with-flagsmith/CLI) (logged in, `flagsmith init` in your repo), git, python3, and `gh` for the PR.

```bash
git clone https://github.com/vasusadariya/flagsmith-prove-it
# Codex
mkdir -p ~/.agents/skills && ln -s "$PWD/flagsmith-prove-it/skills/flagsmith-prove-it" ~/.agents/skills/
# Claude Code
mkdir -p ~/.claude/skills && ln -s "$PWD/flagsmith-prove-it/skills/flagsmith-prove-it" ~/.claude/skills/
```

Then, in a repo bound to Flagsmith: *"Use flagsmith-prove-it to test whether the big checkout button gets more clicks, then ship the winner."*

## Try it without an agent

```bash
S=flagsmith-prove-it/skills/flagsmith-prove-it/scripts
python3 $S/plan.py demo --flag new_checkout --metric checkout_click --guardrail bounce \
  --baseline 0.3 --mde 0.1 --hypothesis "A bigger button raises checkout clicks"
python3 $S/preflight.py demo
python3 $S/launch.py demo --dry-run      # then without --dry-run
FLAGSMITH_ENVIRONMENT=<client key> python3 flagsmith-prove-it/demo/simulate.py \
  --flag new_checkout --event checkout_click --users 900 --rate control=0.30 --rate treatment=0.40
python3 $S/watch.py demo                 # results refresh at most every 5 min
python3 $S/rollout.py demo               # once per approved step
python3 $S/cleanup.py demo refs
```

## Repo layout

```
skills/flagsmith-prove-it/
  SKILL.md               stages, gates, rules (<60 lines)
  scripts/               plan · preflight · launch · watch · rollout · cleanup · state · stats · fs
  references/            safety · stats · experiment-api · sdk (loaded on demand)
demo/
  app/                   Acme Checkout: a one-page app wired to Flagsmith Experimentation
  simulate.py            simulated visitors (exposures + conversions) for the demo
docs/experiments/        reports the skill writes into each cleanup PR
bench/                   token benchmark: Codex with vs without the skill
```

## License
MIT © Vasu Sadariya
