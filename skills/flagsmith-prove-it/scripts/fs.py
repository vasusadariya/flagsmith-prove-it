"""Thin wrapper around the Flagsmith CLI. Every Flagsmith call in this skill goes through here.

- cli(): runs `flagsmith <args> --json`, returns parsed JSON
- api(): runs `flagsmith api <path>` for endpoints the CLI has no command for (experiments)
- Dry-run: reads still run (needed to plan); writes are only collected and printed.
"""
import json, os, shlex, subprocess, sys

DRY = False
PLANNED = []


def set_dry(flag):
    global DRY
    DRY = flag


def _run(argv, stdin=None, mutate=False):
    if DRY and mutate:
        PLANNED.append(" ".join(shlex.quote(a) for a in argv) + (f" <<< '{stdin}'" if stdin else ""))
        return {}
    r = subprocess.run(argv, input=stdin, capture_output=True, text=True)
    if r.returncode != 0:
        msg = (r.stderr or r.stdout).strip().replace("\n", " ")[:300]
        raise RuntimeError(f"`{' '.join(argv[:4])}` failed: {msg}")
    out = r.stdout.strip()
    try:
        data = json.loads(out) if out else {}
        # an API error body (e.g. {"detail": "Authentication credentials were not provided."}) is not data
        if isinstance(data, dict) and set(data) <= {"detail", "code"} and "detail" in data:
            raise RuntimeError(f"Flagsmith API refused `{' '.join(argv[1:3])}`: {data['detail']} "
                               "(inside an agent sandbox the CLI may lack network or keychain access; "
                               "set FLAGSMITH_API_KEY or allow network)")
        return data
    except json.JSONDecodeError:
        raise RuntimeError(f"`{' '.join(argv[:3])}` did not return JSON (network blocked by a sandbox?): {out[:200]}")


def cli(*args, mutate=False):
    return _run(["flagsmith", *args, "--json", "--no-input"], mutate=mutate)


def api(path, method="GET", body=None):
    argv = ["flagsmith", "api", path.lstrip("/"), "-X", method, "--no-input"]
    stdin = None
    if body is not None:
        argv += ["--input", "-"]
        stdin = json.dumps(body, separators=(",", ":"))
    return _run(argv, stdin, mutate=method != "GET")


def results(obj):
    """Normalise list endpoints: paginated {"results": [...]} or a bare list."""
    if isinstance(obj, list):
        return obj
    return obj.get("results", []) if isinstance(obj, dict) else []


def env_key():
    key = os.environ.get("FLAGSMITH_ENVIRONMENT")
    if key:
        return key
    return (cli("config").get("environment") or {}).get("value")


def env_path(key, rest=""):
    return f"api/v1/environments/{key}/{rest}"


def emit(obj, code=0):
    if PLANNED:
        obj = {"dry_run": True, "would_run": PLANNED, **obj}
    print(json.dumps(obj, separators=(",", ":")))
    sys.exit(code)


def _json_errors(exc_type, exc, tb):
    """Any uncaught CLI/API failure becomes one line of JSON instead of a traceback (saves agent tokens)."""
    if issubclass(exc_type, RuntimeError):
        print(json.dumps({"ok": False, "error": str(exc)[:400]}, separators=(",", ":")))
        sys.exit(1)
    sys.__excepthook__(exc_type, exc, tb)


sys.excepthook = _json_errors
