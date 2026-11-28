# Experiment: checkout3

| | |
|---|---|
| Flag | `big_checkout_button` |
| Hypothesis | Changing the small Checkout button to a prominent Place order securely button raises checkout_click because it is easier to notice and inspires confidence. |
| Primary metric | `checkout_click` (planned 356 users per variant) |
| Guardrail | `bounce` |
| Users | control 442, treatment 458 |
| Conversion | control 0.2715, treatment 0.3996 |
| Chance treatment wins | 0.9995347499692753 (lift 0.4717248908296944, 95% CI [0.19246281643657037, 0.7509869652228184]) |
| Sample ratio check p | 0.5938 |
| Verdict | **winner**: shipped `treatment` |
| Closed | 2026-11-28 |

Plan was pre-registered and locked at launch. Full trail: `.flagsmith/journal.log`.
