#!/usr/bin/env python3
"""Stage 6: remove the flag debt.

cleanup.py <name> refs              list code that still reads the flag (agent edits these, keeping the shipped branch)
cleanup.py <name> pr [--dry-run]    verify no refs remain, write the report, commit on a branch, open the PR
cleanup.py <name> archive [--dry-run]   archive the flag (after the PR is merged)
"""
import argparse, datetime, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fs, state  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("name"); p.add_argument("action", choices=["refs", "pr", "archive"])
p.add_argument("--dry-run", action="store_true")
a = p.parse_args()
fs.set_dry(a.dry_run)

st = state.load(a.name)
if not st or st["stage"] != "cleanup":
    fs.emit({"ok": False, "error": f"current stage is {st and st['stage']}"}, 1)
plan, data = st["plan"], st["data"]
flag, decision = plan["flag"], data["watch"]["decision"]


def git(*args, mutate=False):
    if a.dry_run and mutate:
        fs.PLANNED.append("git " + " ".join(args)); return ""
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    if r.returncode and mutate:
        hint = " (.git is read-only: an agent sandbox may block git writes; rerun this step with permission or in your terminal)" \
            if "lock" in r.stderr or "Operation not permitted" in r.stderr or "Read-only" in r.stderr else ""
        fs.emit({"ok": False, "error": f"git {args[0]} failed: {r.stderr.strip()[:200]}{hint}"}, 1)
    return r.stdout.strip()


def refs():
    # code only: docs, reports and the skill itself may mention the flag without reading it
    out = git("grep", "-n", "-I", "-F", flag, "--", ".", ":!.flagsmith", ":!*.md", ":!*.mdx", ":!*.txt")
    return [l[:160] for l in out.splitlines() if l]


if a.action == "refs":
    r = refs()
    try:
        flagsmith_refs = fs.cli("flag", "get", flag).get("code_references")
    except RuntimeError:
        flagsmith_refs = None
    fs.emit({"ok": True, "flagsmith_code_references": flagsmith_refs, "keep": decision, "remove": "control" if decision == "treatment" else "treatment",
             "refs": r[:25], "more": max(0, len(r) - 25),
             "next": "edit each ref: keep the shipped branch, delete the other and the flag check; then cleanup.py pr"})

if a.action in ("pr", "archive") and not a.dry_run and not state.approved(a.name, a.action):
    fs.emit({"ok": False, "error": f"not approved: show the user the change, wait for yes, then `state.py approve {a.name} {a.action} --user-said \"<their reply>\"`"}, 1)

if a.action == "pr":
    r = refs()
    if r:
        fs.emit({"ok": False, "error": "flag still referenced in code", "refs": r[:10]}, 1)
    w = data.get("watch", {}).get("last", {})
    report = f"""# Experiment: {a.name}

| | |
|---|---|
| Flag | `{flag}` |
| Hypothesis | {plan['hypothesis']} |
| Primary metric | `{plan['metric']}` (planned {plan['min_per_variant']} users per variant) |
| Guardrail | `{plan.get('guardrail') or '-'}` |
| Users | control {w.get('users', {}).get('control')}, treatment {w.get('users', {}).get('treatment')} |
| Conversion | control {w.get('rate', {}).get('control')}, treatment {w.get('rate', {}).get('treatment')} |
| Chance treatment wins | {w.get('chance_to_win')} (lift {w.get('lift')}, 95% CI {w.get('ci')}) |
| Sample ratio check p | {w.get('srm_p')} |
| Verdict | **{data['watch'].get('verdict')}**: shipped `{decision}` |
| Closed | {datetime.date.today().isoformat()} |

Plan was pre-registered and locked at launch. Full trail: `.flagsmith/journal.log`.
"""
    branch = f"prove-it/{a.name}-remove-{flag}"
    base = git("rev-parse", "--abbrev-ref", "HEAD") or "main"
    if base == branch:
        fs.emit({"ok": False, "error": f"already on {branch}; switch back to the base branch first"}, 1)
    if git("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"):
        fs.emit({"ok": False, "error": f"branch {branch} already exists (an earlier attempt?)",
                 "fix": f"git branch -D {branch}  (and git push origin --delete {branch} if it was pushed)"}, 1)
    if not a.dry_run:
        os.makedirs("docs/experiments", exist_ok=True)
        with open(f"docs/experiments/{a.name}.md", "w") as f:
            f.write(report)
    git("checkout", "-b", branch, mutate=True)
    git("add", "-u", mutate=True)
    git("add", f"docs/experiments/{a.name}.md", mutate=True)
    git("commit", "-m", f"chore: remove flag {flag} after experiment ({decision} shipped)", mutate=True)
    git("push", "-u", "origin", branch, mutate=True)
    title = f"Remove flag {flag}: {decision} won"
    if a.dry_run:
        fs.PLANNED.append(f"gh pr create --base {base} --head {branch} --title '{title}' --body-file docs/experiments/{a.name}.md")
        url = None
    else:
        r = subprocess.run(["gh", "pr", "create", "--base", base, "--head", branch, "--title", title,
                            "--body-file", f"docs/experiments/{a.name}.md"], capture_output=True, text=True)
        url = r.stdout.strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else None
        state.update(a.name, "cleanup", {"pr": url, "branch": branch, "base": base})
        git("checkout", base, mutate=True)
        if not url:
            fs.emit({"ok": False, "error": f"branch {branch} pushed, but gh pr create failed: {(r.stderr or r.stdout).strip()[:300]}",
                     "fix": f"gh pr create --base {base} --head {branch} --title '{title}' --body-file docs/experiments/{a.name}.md"}, 1)
    fs.emit({"ok": True, "pr": url, "branch": branch, "next": f"after the PR merges and the user pulls: GATE, then state.py approve {a.name} archive --user-said \"<their reply>\" and cleanup.py {a.name} archive"})

if a.action == "archive":
    r = refs()
    if r:
        fs.emit({"ok": False, "error": "code on this branch still reads the flag: merge the cleanup PR and pull first", "refs": r[:10]}, 1)
    fs.cli("feature", "update", flag, "--archive", mutate=True)
    if not a.dry_run:
        state.advance(a.name, "cleanup", {"archived": True})
    fs.emit({"ok": True, "archived": flag, "stage": "done",
             "tokens": sum(st["tokens"].values())})
