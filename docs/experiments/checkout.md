# Experiment: checkout

| | |
|---|---|
| Flag | `big_checkout_button` |
| Hypothesis | Changing the small Checkout button to a prominent Place order securely button will raise checkout_click because the larger, more reassuring call to action is easier to notice and inspires confidence. |
| Primary metric | `checkout_click` (planned 356 users per variant) |
| Guardrail | `bounce` |
| Users | control 453, treatment 447 |
| Conversion | control 0.2693, treatment 0.396 |
| Chance treatment wins | 0.999508184213807 (lift 0.4702937616899549, 95% CI [0.19056323623590493, 0.7500242871440048]) |
| Sample ratio check p | 0.8415 |
| Verdict | **loser**: shipped `control` |
| Closed | 2026-11-26 |

Plan was pre-registered and locked at launch. Full trail: `.flagsmith/journal.log`.
