#!/usr/bin/env python3
"""Stage 4: read experiment results and return ONE verdict.

watch.py <name>            -> {"verdict": wait|winner|loser|inconclusive|broken, ...}
Verdicts winner/loser/inconclusive move the state to rollout with the decision recorded.
Flagsmith's Bayesian engine is the source of truth; stats.py is a local cross-check.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fs, state, stats  # noqa: E402

SRM_P = 0.001
GUARDRAIL_BAD = 0.10   # P(treatment better on guardrail) below this = guardrail hurt


def _metric(payload, metric_id):
    return next((m for m in payload.get("metrics", []) if m.get("metric_id") == metric_id), None)


def evaluate(name, refresh=True):
    st = state.load(name)
    plan, pre, launch = st["plan"], st["data"]["preflight"], st["data"]["launch"]
    key, exp_id = pre["env_key"], launch["experiment_id"]
    base = fs.env_path(key, f"experiments/{exp_id}/")
    refreshed = False
    if refresh:
        for what in ("exposures", "results"):
            try:
                fs.api(base + f"{what}/refresh/", "POST", {})  # async: Flagsmith answers 202 and computes in the background
                refreshed = refreshed or what == "results"
            except RuntimeError:
                pass  # throttled (max once per 5 min) or final
    raw = fs.api(base + "results/")
    # the CLI may return {"results": {...}} or the object itself; accept both
    res = raw.get("results") if isinstance(raw.get("results"), dict) else raw
    payload, as_of = res.get("payload"), res.get("as_of")
    req, err = res.get("refresh_requested_at"), res.get("last_error_at")
    if err and (not as_of or err > as_of):
        return {"verdict": "wait", "why": f"Flagsmith failed computing results at {err}; it will retry on the next refresh (5 min)", "as_of": as_of}
    if req and (not as_of or req > as_of):
        return {"verdict": "wait", "why": f"Flagsmith is computing results (requested {req}); check again in ~2 min. Last results: {as_of or 'none'}"}
    if not payload:
        return {"verdict": "wait", "why": "no results yet: send traffic, then check again (refresh runs at most every 5 min)",
                "response_keys": list(raw)[:8]}

    srm_p = payload.get("srm_p_value")
    if srm_p is not None and srm_p < SRM_P:
        return {"verdict": "broken", "why": f"sample ratio mismatch p={srm_p:.2g}: the split is not {plan['split']}. Check tracking before trusting anything.", "srm_p": srm_p}

    prim = _metric(payload, launch["metrics"][0]["metric"])
    if not prim:
        return {"verdict": "wait", "why": "no results for the primary metric yet"}
    v = prim.get("variants", {})
    c, t = v.get("control") or {}, v.get("treatment") or {}
    n_c, n_t = int(c.get("n", 0)), int(t.get("n", 0))
    inf = (prim.get("inference") or {}).get("treatment") or {}
    ctw = inf.get("chance_to_win")
    out = {"as_of": as_of, "users": {"control": n_c, "treatment": n_t}, "need_per_variant": plan["min_per_variant"],
           "rate": {"control": round(c.get("sum", 0) / n_c, 4) if n_c else None,
                    "treatment": round(t.get("sum", 0) / n_t, 4) if n_t else None},
           "chance_to_win": ctw, "lift": inf.get("lift"), "ci": [inf.get("ci_low"), inf.get("ci_high")], "srm_p": srm_p}
    if srm_p is None and n_c + n_t >= 100:
        ok, srm_p = stats.srm([n_c, n_t], [plan["split"][0], plan["split"][1]])
        out["srm_p"], out["srm_source"] = round(srm_p, 4), "local"
        if not ok:
            return {"verdict": "broken", "why": f"sample ratio mismatch p={srm_p:.2g} (local check): the split is not {plan['split']}.", **out}
    if n_c and n_t:
        local, _ = stats.prob_beats(int(c.get("sum", 0)), n_c, int(t.get("sum", 0)), n_t, draws=20000)
        out["local_check"] = round(local, 4)

    if min(n_c, n_t) < plan["min_per_variant"] or ctw is None:
        pct = round(100 * min(n_c, n_t) / plan["min_per_variant"])
        return {"verdict": "wait", "why": f"{pct}% of planned sample; no early calls (pre-registered stop rule)", **out}

    if len(launch["metrics"]) > 1:
        g = _metric(payload, launch["metrics"][1]["metric"])
        g_ctw = (((g or {}).get("inference") or {}).get("treatment") or {}).get("chance_to_win")
        out["guardrail_chance_ok"] = g_ctw
        if g_ctw is not None and g_ctw < GUARDRAIL_BAD:
            return {"verdict": "loser", "decision": "control", "why": f"wins {plan['metric']} but hurts guardrail {plan['guardrail']}", **out}

    if ctw >= plan["win_threshold"]:
        return {"verdict": "winner", "decision": "treatment", **out}
    if ctw <= 1 - plan["win_threshold"]:
        return {"verdict": "loser", "decision": "control", **out}
    return {"verdict": "inconclusive", "decision": "control", "why": "planned sample reached, no clear winner: keep control", **out}


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else sys.exit("usage: watch.py <name>")
    st = state.load(name)
    if not st or st["stage"] != "watch":
        fs.emit({"ok": False, "error": f"current stage is {st and st['stage']}"}, 1)
    try:
        res = evaluate(name)
    except RuntimeError as e:
        fs.emit({"ok": False, "error": str(e)}, 1)
    state.update(name, "watch", {"last": res})
    if res["verdict"] in ("winner", "loser", "inconclusive"):
        state.advance(name, "watch", {"decision": res["decision"], "verdict": res["verdict"]})
        res["next"] = f"GATE: explain the result, ask to ship '{res['decision']}'. Only after yes: state.py approve {name} rollout --user-said \"<their reply>\", then rollout.py {name}"
    fs.emit({"ok": True, **res})
