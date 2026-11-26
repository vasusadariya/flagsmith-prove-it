#!/usr/bin/env python3
"""Stage 5: ship the decision in steps, with a health check before every step.
Each call does ONE step, so the agent asks the user before each one.

rollout.py <name> [--dry-run] [--confirm-env <env name>] [--health-cmd "<shell cmd>"]

treatment decision: treatment share 50% -> 75% -> 100% (experiment completed, variant served to all).
  Raising the share only moves control users to treatment, never back, so nobody flip-flops.
control decision: one step, the experiment is completed serving control.
A failed health check runs the rollback script and stops.
"""
import argparse, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fs, state  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("name"); p.add_argument("--dry-run", action="store_true")
p.add_argument("--confirm-env", default=""); p.add_argument("--health-cmd", default="")
a = p.parse_args()
fs.set_dry(a.dry_run)

st = state.load(a.name)
if not st or st["stage"] != "rollout":
    fs.emit({"ok": False, "error": f"current stage is {st and st['stage']}"}, 1)
plan, pre, launch = st["plan"], st["data"]["preflight"], st["data"]["launch"]
decision = st["data"]["watch"]["decision"]
key, flag, exp_id = pre["env_key"], plan["flag"], launch["experiment_id"]
base = fs.env_path(key, f"experiments/{exp_id}/")

if pre["prod"] and a.confirm_env != pre["env_name"] and not a.dry_run:
    fs.emit({"ok": False, "error": "production step: ask the user to type the environment name, then pass --confirm-env", "env": pre["env_name"]}, 1)

if not a.dry_run and not state.approved(a.name, "rollout"):
    fs.emit({"ok": False, "error": f"not approved: tell the user what the next step serves, wait for yes, then `state.py approve {a.name} rollout --user-said \"<their reply>\"`"}, 1)

steps = [75, 100] if decision == "treatment" else [100]
done = st["data"].get("rollout", {}).get("steps_done", 0)
target = steps[done]


def health():
    checks = {}
    try:
        fs.cli("eval", flag, "--test"); checks["flag_serving"] = True
    except RuntimeError as e:
        checks["flag_serving"] = False; checks["error"] = str(e)[:200]
    if a.health_cmd:
        checks["health_cmd"] = subprocess.run(a.health_cmd, shell=True, capture_output=True).returncode == 0
    return all(v for k, v in checks.items() if k != "error"), checks


if done > 0 and not a.dry_run:
    ok, checks = health()
    if not ok:
        rb = launch["rollback"]
        rc = subprocess.run(["bash", rb], capture_output=True, text=True).returncode
        state.log(a.name, f"health check failed at step {done}: {checks}; rollback rc={rc}")
        state.update(a.name, "rollout", {"rolled_back": True, "checks": checks})
        fs.emit({"ok": False, "verdict": "rolled_back", "checks": checks, "rollback": rb, "rollback_rc": rc}, 1)

if target < 100:
    fs.api(base + "rollout/", "PATCH", {
        "enabled": True, "rollout_percentage": round(plan["traffic"] * 100, 2),
        "feature_state_value": {"type": "string", "value": "control"},
        "multivariate_feature_state_values": [
            {"multivariate_feature_option": launch["treatment_option_id"], "percentage_allocation": target}]})
else:
    body = {"rollout_decision": "variant", "rollout_variant": launch["treatment_option_id"]} \
        if decision == "treatment" else {"rollout_decision": "control"}
    fs.api(base + "complete/", "POST", body)

out = {"ok": True, "decision": decision, "step": f"{done + 1}/{len(steps)}", "serving": f"{decision} to {target}%",
       "rollback": launch["rollback"]}
if not a.dry_run:
    state.update(a.name, "rollout", {"steps_done": done + 1})
    if done + 1 == len(steps):
        state.advance(a.name, "rollout", {"completed": True})
        out["next"] = f"run cleanup.py {a.name} refs, edit the code, show the diff. GATE: only after yes, state.py approve {a.name} pr --user-said \"<their reply>\", then cleanup.py {a.name} pr"
    else:
        out["next"] = f"GATE: ask to go to {steps[done + 1]}%. Only after yes: state.py approve {a.name} rollout --user-said \"<their reply>\", then rollout.py {a.name}"
fs.emit(out)
