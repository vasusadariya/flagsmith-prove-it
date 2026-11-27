#!/usr/bin/env python3
"""Stage 2: check everything before launch. Prints one JSON line.
preflight.py <name>
"""
import os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fs, state  # noqa: E402

name = sys.argv[1] if len(sys.argv) > 1 else sys.exit("usage: preflight.py <name>")


def fail(check, fix):
    fs.emit({"ok": False, "check": check, "fix": fix}, 1)


for b in ("flagsmith", "git", "python3"):
    if not shutil.which(b):
        fail(b, f"install {b}")

st = state.load(name)
if not st:
    fail("plan", "run scripts/plan.py first")
if st["stage"] == "plan":
    fail("approval", f"plan not approved: show the plan to the user, wait for yes, then state.py approve {name} plan --user-said \"<their reply>\"")
if st["stage"] != "preflight":
    fail("stage", f"current stage is {st['stage']}")
plan = st["plan"]

try:
    fs.cli("auth", "status")
except RuntimeError:
    if not os.environ.get("FLAGSMITH_API_KEY"):
        fail("auth", "run: flagsmith login (or set FLAGSMITH_API_KEY)")

key = fs.env_key()
if not key:
    fail("environment", "run: flagsmith init (or set FLAGSMITH_ENVIRONMENT)")

try:
    env_name = fs.cli("environment", "get", key).get("name", "")
except RuntimeError as e:
    fail("environment", f"cannot read environment {key}: {e}")

try:
    wh = fs.api(fs.env_path(key, "warehouse-connections/"))
except RuntimeError as e:
    fail("api", str(e))
if not fs.results(wh):
    fail("warehouse", "Experimentation is not set up for this environment: open the Experiments tab in the Flagsmith dashboard and connect the managed warehouse once")

existing = next((f for f in fs.results(fs.cli("feature", "list")) if f.get("name") == plan["flag"]), None)
archived = False
if not existing:
    archived = any(f.get("name") == plan["flag"] for f in fs.results(fs.cli("feature", "list", "--include-archived")))

busy = [e["name"] for e in fs.results(fs.api(fs.env_path(key, "experiments/")))
        if e.get("status") == "running" and (e.get("feature") or {}).get("name") == plan["flag"]]
if busy:
    fail("conflict", f"flag already has a running experiment: {busy[0]}")

data = {"env_key": key, "env_name": env_name, "prod": "prod" in env_name.lower(),
        "flag_exists": bool(existing) or archived, "flag_archived": archived, "gh": bool(shutil.which("gh"))}
state.advance(name, "preflight", data)
fs.emit({"ok": True, **data})
