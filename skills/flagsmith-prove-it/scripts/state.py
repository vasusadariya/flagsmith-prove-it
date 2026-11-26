#!/usr/bin/env python3
"""State machine for flagsmith-prove-it. Stdlib only. Prints compact JSON.

Usage:
  state.py status <name>
  state.py tokens <name> <stage> <count>
  state.py log <name> <message>
  state.py reset <name>                 # only before launch
  state.py approve <name> <gate> --user-said "<user's exact reply>"
                                        # gates: plan | launch | rollout | pr | archive
Other scripts import load/save/init/advance/log.
"""
import json, os, re, sys, datetime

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
    st = {"name": name, "stage": "plan", "created": now(), "locked": False,
          "plan": plan, "data": {}, "approvals": {}, "history": [], "tokens": {}}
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


GATES = {"plan": "plan", "launch": "launch", "rollout": "rollout", "pr": "cleanup", "archive": "cleanup"}


def gate_key(st, gate):
    if gate == "rollout":
        return f"rollout-{st['data'].get('rollout', {}).get('steps_done', 0) + 1}"
    return gate


YES = re.compile(r"\b(yes|yep|yeah|y|approve[d]?|go ahead|ship it|do it|confirm(ed)?|lgtm|proceed with (the )?(launch|rollout|pr|plan|archive))\b", re.I)
NOT_YES = re.compile(r"\b(no|not|don'?t|wait|stop|hold|cancel)\b", re.I)


def approve(name, gate, said=""):
    said = (said or "").strip()
    if not said or not YES.search(said) or NOT_YES.search(said):
        raise StateError(f"'{said}' is not an explicit yes for gate '{gate}'. Ask the user the gate question and wait; "
                         "'continue' or silence is not approval.")
    st = load(name)
    if gate not in GATES:
        raise StateError(f"unknown gate {gate}; use one of {list(GATES)}")
    if st["stage"] != GATES[gate]:
        raise StateError(f"gate '{gate}' belongs to stage {GATES[gate]}, current stage is {st['stage']}")
    if gate == "launch" and not st["data"].get("launch", {}).get("dry_run_shown"):
        raise StateError("show the user `launch.py --dry-run` before approving launch")
    key = gate_key(st, gate)
    st.setdefault("approvals", {})[key] = now()
    st.setdefault("approval_quotes", {})[key] = said[:200]
    save(st); log(name, f"user approved {key}: \"{said[:200]}\"")
    if gate == "plan":
        st = advance(name, "plan")
    return key, st


def approved(name, gate):
    st = load(name)
    return gate_key(st, gate) in st.get("approvals", {})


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
        d = st["data"]
        w = d.get("watch", {})
        stage = st["stage"]
        nxt = {
            "plan": f"GATE: show the plan and ask. After an explicit yes: state.py approve {name} plan --user-said \"<reply>\"",
            "preflight": f"run preflight.py {name}",
            "launch": f"launch.py {name} --dry-run, show it and ask (GATE)",
            "watch": f"run watch.py {name}",
            "rollout": f"GATE: explain the verdict below, ask to ship '{w.get('decision')}'. After yes: approve rollout, then rollout.py {name}",
            "cleanup": f"cleanup.py {name} refs, edit code, show diff, ask (GATE pr)",
            "done": "nothing left: report the summary",
        }[stage]
        _out({"name": name, "stage": stage, "next": nxt,
              "decision": w.get("decision"), "verdict": w.get("verdict"),
              "last_result": {k: w.get("last", {}).get(k) for k in ("why", "rate", "chance_to_win", "lift", "guardrail_chance_ok", "users")} if w.get("last") else None,
              "rollout_steps_done": d.get("rollout", {}).get("steps_done", 0),
              "experiment_id": d.get("launch", {}).get("experiment_id"), "flag": st["plan"]["flag"],
              "approvals": list(st.get("approvals", {})), "tokens": sum(st["tokens"].values())})
    if not st:
        _out({"error": f"no experiment '{name}'"}, 1)
    if cmd == "tokens":
        st["tokens"][sys.argv[3]] = int(sys.argv[4]); save(st)
        _out({"ok": True, "total_tokens": sum(st["tokens"].values())})
    if cmd == "approve":
        try:
            said = sys.argv[sys.argv.index("--user-said") + 1] if "--user-said" in sys.argv else ""
            key, st = approve(name, sys.argv[3], said)
        except (StateError, IndexError, ValueError) as e:
            _out({"ok": False, "error": str(e)}, 1)
        _out({"ok": True, "approved": key, "stage": st["stage"]})
    if cmd == "log":
        log(name, " ".join(sys.argv[3:])); _out({"ok": True})
    if cmd == "reset":
        if st["locked"]:
            _out({"error": "launched experiments cannot be reset; use rollback"}, 1)
        os.remove(path(name)); log(name, "reset"); _out({"ok": True})
    _out({"error": f"unknown command {cmd}"}, 2)
