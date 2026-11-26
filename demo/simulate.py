#!/usr/bin/env python3
"""Simulated traffic for the demo experiment (allowed by the hackathon rules).

For each fake user: ask Flagsmith which variant they get, send a $flag_exposure event,
then send the conversion event with the variant's true rate. Stdlib only.

FLAGSMITH_ENVIRONMENT=<client key> python3 demo/simulate.py --flag new_checkout \
    --event checkout_click --users 900 --rate control=0.30 --rate treatment=0.40 \
    [--guardrail bounce --guardrail-rate control=0.5 --guardrail-rate treatment=0.5]
"""
import argparse, json, os, random, time, urllib.error, urllib.request, uuid

p = argparse.ArgumentParser()
p.add_argument("--flag", required=True); p.add_argument("--event", required=True)
p.add_argument("--users", type=int, default=900); p.add_argument("--rate", action="append", default=[])
p.add_argument("--guardrail"); p.add_argument("--guardrail-rate", action="append", default=[])
p.add_argument("--sdk-url", default=os.environ.get("FLAGSMITH_SDK_URL", "https://edge.api.flagsmith.com/api/v1/"))
p.add_argument("--events-url", default=os.environ.get("FLAGSMITH_EVENTS_URL", "https://events.api.flagsmith.com/v1/events"))
p.add_argument("--seed", type=int, default=42); p.add_argument("--prefix", default="sim")
a = p.parse_args()
KEY = os.environ["FLAGSMITH_ENVIRONMENT"]
rates = {k: float(v) for k, v in (r.split("=") for r in a.rate)}
grates = {k: float(v) for k, v in (r.split("=") for r in a.guardrail_rate)}
rnd = random.Random(a.seed)
H = {"X-Environment-Key": KEY, "Content-Type": "application/json; charset=utf-8",
     "Flagsmith-SDK-User-Agent": "prove-it-simulator/0.2"}


def req(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=H), timeout=20) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} from {url}: {e.read()[:300].decode(errors='replace')}")


def variant_of(uid):
    flags = req(f"{a.sdk_url}identities/?identifier={uid}").get("flags", [])
    f = next((f for f in flags if f["feature"]["name"] == a.flag), None)
    return str(f["feature_state_value"]) if f and f.get("enabled") else None


batch, seen, conv = [], {}, {}
for i in range(a.users):
    uid = f"{a.prefix}-{uuid.UUID(int=rnd.getrandbits(128)).hex[:12]}"
    v = variant_of(uid)
    if v is None:
        continue
    ts = int(time.time() * 1000)
    seen[v] = seen.get(v, 0) + 1
    batch.append({"event": "$flag_exposure", "feature_name": a.flag, "identifier": uid, "timestamp": ts, "value": v})
    converted = rnd.random() < rates.get(v, 0)
    if converted:
        conv[v] = conv.get(v, 0) + 1
        batch.append({"event": a.event, "identifier": uid, "timestamp": ts + 1000})
    # a bounce is leaving WITHOUT ordering, so only non-converters can bounce
    # --guardrail-rate is the bounce rate among visitors who did not convert
    if a.guardrail and not converted and rnd.random() < grates.get(v, 0):
        batch.append({"event": a.guardrail, "identifier": uid, "timestamp": ts + 2000})
    if len(batch) >= 400:
        req(a.events_url, {"events": batch}); batch = []
if batch:
    req(a.events_url, {"events": batch})
print(json.dumps({"exposed": seen, "converted": conv}))
