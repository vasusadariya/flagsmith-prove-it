#!/usr/bin/env python3
"""Stage 3: create the flag, variants, metrics and experiment, then start it.
Writes the rollback script BEFORE changing anything.

launch.py <name> [--dry-run] [--confirm-env <environment name>]
"""
import argparse, json, os, stat, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fs, state  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("name"); p.add_argument("--dry-run", action="store_true"); p.add_argument("--confirm-env", default="")
a = p.parse_args()
fs.set_dry(a.dry_run)


def fail(msg, **kw):
    fs.emit({"ok": False, "error": msg, **kw}, 1)


st = state.load(a.name)
if not st or st["stage"] != "launch":
    fail(f"current stage is {st and st['stage']}; launch needs preflight first")
plan, pre = st["plan"], st["data"]["preflight"]
key, flag = pre["env_key"], plan["flag"]

if a.dry_run:
    state.update(a.name, "launch", {"dry_run_shown": True})
elif not state.approved(a.name, "launch"):
    fail(f"not approved: show the user `launch.py {a.name} --dry-run`, wait for yes, then `state.py approve {a.name} launch --user-said \"<their reply>\"`")

if pre["prod"] and a.confirm_env != pre["env_name"] and not a.dry_run:
    fail("production environment: ask the user to type the environment name, then pass --confirm-env", env=pre["env_name"])

rb_dir = os.path.join(state.ROOT, "rollback"); os.makedirs(rb_dir, exist_ok=True)
rb_path = os.path.join(rb_dir, f"{a.name}.sh")


def write_rollback(exp_id=None):
    lines = ["#!/usr/bin/env bash", f"# Rollback for prove-it experiment '{a.name}'. Safe to run more than once.", "set -u"]
    if exp_id:
        lines.append(f"flagsmith api {fs.env_path(key, f'experiments/{exp_id}/complete/')} -X POST --no-input --input - "
                     "<<< '{\"rollout_decision\":\"control\"}' && echo 'experiment completed: serving control'")
    if not pre["flag_exists"]:
        lines.append(f"# the flag was created by this experiment; kill switch if control is not enough:")
        lines.append(f"# flagsmith flag disable {flag}")
    else:
        lines.append(f"# previous flag state is saved in {a.name}.before.json")
    if pre.get("flag_archived"):
        lines.append(f"# the flag was archived before this experiment; re-archive after rollback:")
        lines.append(f"# flagsmith feature update {flag} --archive")
    lines.append(f"python3 {os.path.join(HERE, 'state.py')} log {a.name} rollback run")
    if a.dry_run:
        return
    with open(rb_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    os.chmod(rb_path, os.stat(rb_path).st_mode | stat.S_IEXEC)


# 1. snapshot + rollback first
if pre["flag_exists"] and not a.dry_run:
    with open(os.path.join(rb_dir, f"{a.name}.before.json"), "w") as f:
        json.dump(fs.cli("flag", "get", flag), f, indent=2)
write_rollback()

# 2. flag and variant (an archived flag from an earlier experiment is restored, not recreated)
if pre.get("flag_archived"):
    fs.cli("feature", "update", flag, "--unarchive", mutate=True)
if not pre["flag_exists"]:
    fs.cli("feature", "create", flag, "--value", "control", "--enabled",
           "--description", f"prove-it: {plan['hypothesis']}"[:250], mutate=True)
feature = {} if (a.dry_run and not pre["flag_exists"]) else fs.cli("feature", "get", flag)
options = feature.get("multivariate_options") or feature.get("variants") or []
treat = next((o for o in options if o.get("key") == "treatment"), None)
if not treat:
    fs.cli("feature", "variant", "add", flag, "--key", "treatment", "--value", "treatment", "--weight", "0", mutate=True)
    if not a.dry_run:
        feature = fs.cli("feature", "get", flag)
        options = feature.get("multivariate_options") or feature.get("variants") or []
        treat = next((o for o in options if o.get("key") == "treatment"), None)
        if not treat:
            fail("variant 'treatment' not found after creating it", feature_keys=list(feature)[:10])

# 3. metrics (reuse by event name, else create)
existing = {m.get("definition", {}).get("event"): m for m in fs.results(fs.api(fs.env_path(key, "experiment-metrics/")))}
wanted = [(plan["metric"], "up", "increase")]
if plan.get("guardrail"):
    gd = plan.get("guardrail_direction", "down")
    wanted.append((plan["guardrail"], gd, "not_increase" if gd == "down" else "not_decrease"))
metric_refs = []
for event, direction, expected in wanted:
    m = existing.get(event) or fs.api(fs.env_path(key, "experiment-metrics/"), "POST", {
        "name": event, "description": f"prove-it {a.name}", "aggregation": "occurrence",
        "direction": direction, "definition": {"version": 1, "event": event}})
    metric_refs.append({"metric": m.get("id", f"<id of {event}>"), "expected_direction": expected, "event": event})

# 4. experiment, then start
body = {
    "feature": feature.get("id", "<feature id>"), "name": a.name, "hypothesis": plan["hypothesis"] or a.name,
    "metrics": [{"metric": r["metric"], "expected_direction": r["expected_direction"]} for r in metric_refs],
    "experiment_rollout": {
        "enabled": True, "rollout_percentage": round(plan["traffic"] * 100, 2),
        "feature_state_value": {"type": "string", "value": "control"},
        "multivariate_feature_state_values": [
            {"multivariate_feature_option": (treat or {}).get("id", "<treatment id>"),
             "percentage_allocation": round(plan["split"][1] * 100, 2)}]},
}
exp = fs.api(fs.env_path(key, "experiments/"), "POST", body)
exp_id = exp.get("id", "<experiment id>")
write_rollback(exp.get("id"))
fs.api(fs.env_path(key, f"experiments/{exp_id}/start/"), "POST", {})

out = {"ok": True, "experiment_id": exp_id, "feature_id": feature.get("id"),
       "treatment_option_id": (treat or {}).get("id"), "metrics": metric_refs,
       "rollback": rb_path, "kill_switch": f"flagsmith flag disable {flag}"}
if a.dry_run:
    out["next"] = f"GATE: show would_run to the user and wait. Only after yes: state.py approve {a.name} launch --user-said \"<their reply>\""
else:
    state.advance(a.name, "launch", out)
    out["next"] = "wrap the code path (references/sdk.md), deploy, then run watch.py"
fs.emit(out)
