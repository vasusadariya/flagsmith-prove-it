# Demo video script (target 3:00, max 4:00)

Record the screen at 1080p. Terminal font large (18–20 pt). Split screen: Codex left, browser/terminal right.
Data wait is cut: say "five minutes later" and jump.

## 0:00–0:20 · The problem
On screen: the README header.
> "Coding agents can now ship features. But shipping safely is a whole job: test it, read the stats honestly,
> roll out carefully, and delete the flag afterwards. Agents usually do one command and stop.
> flagsmith-prove-it is an Agent Skill that does the whole job with the Flagsmith CLI."

## 0:20–0:40 · The app and the question
On screen: `demo/app` in the browser, small "Checkout" button.
> "Acme's checkout page. Hypothesis: a big 'Place order securely' button gets more checkout clicks.
> One prompt to Codex."

Paste:
```
Use the flagsmith-prove-it skill. I think the big "Place order securely" checkout button will get more checkout clicks than the small "Checkout" button. Prove it with an experiment on the flag big_checkout_button (metric: checkout_click, guardrail: bounce, lower is better), then ship the winner and clean up the flag. Baseline click rate is about 30%; a 10-point lift is worth detecting. Experiment name: checkout2.
```

## 0:40–1:10 · Plan + launch, with gates
Show Codex: hypothesis, **356 users per variant**, then it **stops and asks**.
> "It pre-registers the plan: the sample size and the stop rule are locked before any data exists."
Type `yes`. Codex runs preflight, shows the **launch dry run**, stops again. Type `yes, launch it`.
> "Every change that touches users needs my yes, and the scripts enforce it: an agent can't approve itself,
> and 'continue' doesn't count. The rollback script is written before the first change."
Flash `.flagsmith/rollback/checkout2.sh` and the journal line `user approved launch: "yes, launch it"`.

## 1:10–1:30 · Traffic
Right terminal: run `demo/simulate.py` (900 visitors). Show the Flagsmith dashboard experiment page briefly.
> "Simulated visitors, as the rules allow. Events go to Flagsmith Experimentation."
Cut: "Five minutes later."

## 1:30–2:05 · The verdict
Type `Check the checkout2 experiment results.`
Codex: winner, chance to win, lift, split check OK, guardrail OK, then asks to ship.
> "It uses Flagsmith's Bayesian results, cross-checks them locally, checks the traffic split and the
> bounce guardrail. Yesterday the same skill refused to ship a 'winner' that raised bounces." (flash `docs/experiments/checkout.md`)

## 2:05–2:30 · Staged rollout
`yes, ship it` → 75% → asks → `yes` → 100%, experiment completed.
> "Staged rollout. It only ever moves users from control to the winner, never back, with a health check
> between steps and automatic rollback if one fails."

## 2:30–2:50 · No flag debt
Codex removes the losing branch in `app.js`, shows the diff, asks, opens the PR. Show the PR on GitHub with
the experiment report. Merge. `archive`.
> "It removes the dead code, opens the PR with the experiment report, and archives the flag only after
> no code reads it."

## 2:50–3:00 · Numbers
On screen: README token table.
> "Whole job, six stages, about N thousand tokens, because the agent only ever reads one line of JSON per step.
> flagsmith-prove-it. Prove it, ship it, clean it."

## Checklist before recording
- [ ] `git checkout main && git pull`; app has the flag code (`grep big_checkout_button demo/app/app.js`)
- [ ] `gh api user --jq .login` prints `vasusadariya`
- [ ] Codex started in the repo with network access; fresh session
- [ ] New experiment name (`checkout2`), so old state does not interfere
- [ ] Notifications off, terminal history cleared
