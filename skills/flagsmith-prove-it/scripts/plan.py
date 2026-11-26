#!/usr/bin/env python3
"""Stage 1: write and pre-register the experiment plan.

plan.py <name> --flag <feature> --metric <event> [--guardrail <event>]
        --baseline <rate> --mde <absolute lift> [--hypothesis "..."]
        [--split 0.5,0.5] [--traffic 1.0] [--daily <visitors/day>] [--env <name>]
"""
import argparse, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stats import sample_size  # noqa: E402
import state  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("name"); p.add_argument("--flag", required=True)
p.add_argument("--metric", required=True); p.add_argument("--guardrail")
p.add_argument("--guardrail-direction", choices=["up", "down"], default="down", help="which way is better for the guardrail")
p.add_argument("--baseline", type=float, required=True); p.add_argument("--mde", type=float, required=True)
p.add_argument("--hypothesis", required=True, help='"Changing X will raise <metric> because Y"'); p.add_argument("--split", default="0.5,0.5")
p.add_argument("--traffic", type=float, default=1.0); p.add_argument("--daily", type=int)
p.add_argument("--env", default="")
a = p.parse_args()

split = [float(x) for x in a.split.split(",")]
if abs(sum(split) - 1) > 1e-6:
    print(json.dumps({"error": "split must sum to 1"})); sys.exit(1)

per_variant = sample_size(a.baseline, a.mde)
plan = {
    "flag": a.flag, "env": a.env, "hypothesis": a.hypothesis,
    "metric": a.metric, "guardrail": a.guardrail, "guardrail_direction": a.guardrail_direction,
    "baseline": a.baseline, "mde": a.mde, "split": split, "traffic": a.traffic,
    "min_per_variant": per_variant, "min_total": per_variant * len(split),
    "stop_rule": "decide only after min_per_variant users in every variant",
    "win_threshold": 0.95,
}
if a.daily:
    plan["est_days"] = math.ceil(plan["min_total"] / (a.daily * a.traffic))

try:
    state.init(a.name, plan)
except state.StateError as e:
    print(json.dumps({"error": str(e)})); sys.exit(1)
print(json.dumps({"ok": True, "plan": plan,
                  "next": f"GATE: show this plan to the user and wait. Only after they say yes: state.py approve {a.name} plan --user-said \"<their reply>\""},
                 separators=(",", ":")))
