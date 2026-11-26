#!/usr/bin/env python3
"""State machine for flagsmith-prove-it. Stdlib only. Prints compact JSON.

Usage:
  state.py status <name>
  state.py tokens <name> <stage> <count>
  state.py log <name> <message>
  state.py reset <name>                 # only before launch
Other scripts import load/save/init/advance/log.
"""
import json, os, sys, datetime

STAGES = ["plan", "preflight", "launch", "watch", "rollout", "cleanup", "done"]
ROOT = os.environ.get("PROVE_IT_DIR", ".flagsmith")


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def path(name):
    return os.path.join(ROOT, "experiments", f"{name}.json")


def load(name):
    p = path(name)
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def save(st):
    os.makedirs(os.path.dirname(path(st["name"])), exist_ok=True)
    with open(path(st["name"]), "w") as f:
        json.dump(st, f, indent=2)


def log(name, msg):
    os.makedirs(ROOT, exist_ok=True)
    with open(os.path.join(ROOT, "journal.log"), "a") as f:
        f.write(f"{now()} [{name}] {msg}\n")


class StateError(Exception):
    pass


def init(name, plan):
    st = load(name)
    if st and st.get("locked"):
        raise StateError("plan is locked; it cannot change after launch")
    st = {"name": name, "stage": "preflight", "created": now(), "locked": False,
          "plan": plan, "data": {}, "history": [{"at": now(), "stage": "plan"}], "tokens": {}}
    save(st); log(name, f"plan written: {json.dumps(plan, separators=(',', ':'))}")
    return st


def update(name, stage, extra):
    """Store stage data without moving on (e.g. rollout steps)."""
    st = load(name)
    st["data"].setdefault(stage, {}).update(extra)
    save(st)
    return st


def advance(name, stage, extra=None):
    st = load(name)
    if not st:
        raise StateError(f"no experiment '{name}'; run plan.py first")
    if st["stage"] != stage:
        raise StateError(f"current stage is {st['stage']}, not {stage}")
    st["data"].setdefault(stage, {}).update(extra or {})
    if stage == "launch":
        st["locked"] = True
    st["history"].append({"at": now(), "stage": stage})
    st["stage"] = STAGES[STAGES.index(stage) + 1]
    save(st); log(name, f"{stage} done")
    return st


def _out(obj, code=0):
    print(json.dumps(obj, separators=(",", ":"))); sys.exit(code)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        _out({"error": __doc__.strip()}, 2)
    cmd, name = sys.argv[1], sys.argv[2]
    st = load(name)
    if cmd == "status":
        if not st:
            _out({"name": name, "stage": "plan", "next": "run scripts/plan.py"})
        _out({"name": name, "stage": st["stage"], "locked": st["locked"], "plan": st["plan"],
              "data": {k: v for k, v in st["data"].items() if k in ("preflight", "launch", "rollout")},
              "tokens": sum(st["tokens"].values())})
    if not st:
        _out({"error": f"no experiment '{name}'"}, 1)
    if cmd == "tokens":
        st["tokens"][sys.argv[3]] = int(sys.argv[4]); save(st)
        _out({"ok": True, "total_tokens": sum(st["tokens"].values())})
    if cmd == "log":
        log(name, " ".join(sys.argv[3:])); _out({"ok": True})
    if cmd == "reset":
        if st["locked"]:
            _out({"error": "launched experiments cannot be reset; use rollback"}, 1)
        os.remove(path(name)); log(name, "reset"); _out({"ok": True})
    _out({"error": f"unknown command {cmd}"}, 2)
