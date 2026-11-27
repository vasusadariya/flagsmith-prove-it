# Experiment: checkout2

| | |
|---|---|
| Flag | `big_checkout_button` |
| Hypothesis | Changing the small Checkout button to a prominent Place order securely button will raise checkout_click because it is easier to notice and inspires confidence. |
| Primary metric | `checkout_click` (planned 356 users per variant) |
| Guardrail | `bounce` |
| Users | control 454, treatment 432 |
| Conversion | control 0.2996, treatment 0.3681 |
| Chance treatment wins | 0.9741749445557 (lift 0.2286560457516341, 95% CI [-0.0016362153993571271, 0.45894830690262534]) |
| Sample ratio check p | 0.4598 |
| Verdict | **winner**: shipped `treatment` |
| Closed | 2026-11-28 |

Plan was pre-registered and locked at launch. Full trail: `.flagsmith/journal.log`.
