#!/usr/bin/env python3
"""State machine for flagsmith-prove-it. Stdlib only. Prints compact JSON.

Usage:
  state.py status <name>
  state.py init <name> <json>          # used by plan.py
  state.py advance <name> <stage> [json]
  state.py tokens <name> <stage> <count>
  state.py log <name> <message>
"""
import json, os, sys, datetime

STAGES = ["plan", "preflight", "launch", "watch", "rollout", "cleanup", "done"]
ROOT = os.environ.get("PROVE_IT_DIR", ".flagsmith/experiments")


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def path(name):
    return os.path.join(ROOT, f"{name}.json")


def load(name):
    p = path(name)
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def save(state):
    os.makedirs(ROOT, exist_ok=True)
    with open(path(state["name"]), "w") as f:
        json.dump(state, f, indent=2)


def log(name, msg):
    os.makedirs(".flagsmith", exist_ok=True)
    with open(".flagsmith/journal.log", "a") as f:
        f.write(f"{now()} [{name}] {msg}\n")


def out(obj, code=0):
    print(json.dumps(obj, separators=(",", ":")))
    sys.exit(code)


def next_stage(stage):
    i = STAGES.index(stage)
    return STAGES[min(i + 1, len(STAGES) - 1)]


def main(argv):
    if len(argv) < 3:
        out({"error": __doc__.strip()}, 2)
    cmd, name = argv[1], argv[2]
    st = load(name)

    if cmd == "status":
        if not st:
            out({"name": name, "stage": "plan", "next": "run scripts/plan.py"})
        out({"name": name, "stage": st["stage"], "locked": st.get("locked", False),
             "plan": st.get("plan", {}), "last": st.get("history", [])[-1:]})

    if cmd == "init":
        if st and st.get("locked"):
            out({"error": "plan is locked; it cannot change after launch"}, 1)
        st = {"name": name, "stage": "preflight", "created": now(), "locked": False,
              "plan": json.loads(argv[3]), "history": [], "tokens": {}}
        st["history"].append({"at": now(), "stage": "plan", "ok": True})
        save(st); log(name, "plan written")
        out({"ok": True, "stage": st["stage"]})

    if not st:
        out({"error": f"no experiment '{name}'; run plan.py first"}, 1)

    if cmd == "advance":
        done = argv[3]
        if done != st["stage"]:
            out({"error": f"current stage is {st['stage']}, not {done}"}, 1)
        extra = json.loads(argv[4]) if len(argv) > 4 else {}
        st.setdefault("data", {})[done] = extra
        if done == "launch":
            st["locked"] = True
        st["history"].append({"at": now(), "stage": done, "ok": True})
        st["stage"] = next_stage(done)
        save(st); log(name, f"{done} done")
        out({"ok": True, "stage": st["stage"]})

    if cmd == "tokens":
        st["tokens"][argv[3]] = int(argv[4]); save(st)
        out({"ok": True, "total_tokens": sum(st["tokens"].values())})

    if cmd == "log":
        log(name, " ".join(argv[3:])); out({"ok": True})

    out({"error": f"unknown command {cmd}"}, 2)


if __name__ == "__main__":
    main(sys.argv)
