#!/usr/bin/env python3
"""Stats helpers for flagsmith-prove-it. Stdlib only.

- sample_size: visitors per variant for a two-proportion test
- srm: sample ratio mismatch (chi-square) check
- prob_beats: Bayesian P(variant beats control), Beta(1,1) prior, Monte Carlo

Used by plan.py and watch.py. Flagsmith's own engine is the source of truth for
win probability; prob_beats is a local cross-check and fallback.
"""
import math, random


def _z(p):
    # inverse normal CDF (Acklam approximation), good to ~1e-9
    a = [-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02,
         1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00]
    b = [-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02,
         6.680131188771972e01, -1.328068155288572e01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00,
         -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00,
         3.754408661907416e00]
    lo, hi = 0.02425, 1 - 0.02425
    if p < lo:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > hi:
        return -_z(1 - p)
    q = p - 0.5; r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def sample_size(baseline, mde, alpha=0.05, power=0.8):
    """Visitors per variant. mde is absolute (0.05 = +5 points)."""
    p1, p2 = baseline, baseline + mde
    if not (0 < p1 < 1 and 0 < p2 < 1):
        raise ValueError("baseline and baseline+mde must be between 0 and 1")
    za, zb = _z(1 - alpha / 2), _z(power)
    pbar = (p1 + p2) / 2
    n = (za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2 / mde ** 2
    return math.ceil(n)


def _chi2_sf(x, k):
    # survival function of chi-square, via regularized upper gamma (series/continued fraction)
    s, z = k / 2.0, x / 2.0
    if z <= 0:
        return 1.0
    if z < s + 1:
        term = total = 1.0 / s; n = s
        for _ in range(500):
            n += 1; term *= z / n; total += term
            if term < total * 1e-12: break
        p = total * math.exp(-z + s * math.log(z) - math.lgamma(s))
        return max(0.0, 1.0 - p)
    b = z + 1 - s; c = 1e300; d = 1 / b; h = d
    for i in range(1, 500):
        an = -i * (i - s); b += 2
        d = an * d + b; d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = b + an / c; c = c if abs(c) > 1e-300 else 1e-300
        delta = d * c; h *= delta
        if abs(delta - 1) < 1e-12: break
    return h * math.exp(-z + s * math.log(z) - math.lgamma(s))


def srm(counts, weights, threshold=0.001):
    """counts: observed users per variant; weights: planned split (sums to 1).
    Returns (ok, p_value). p < threshold means the split is broken."""
    total = sum(counts)
    if total == 0:
        return False, 0.0
    chi = sum((o - total * w) ** 2 / (total * w) for o, w in zip(counts, weights))
    p = _chi2_sf(chi, len(counts) - 1)
    return p >= threshold, p


def prob_beats(conv_a, n_a, conv_b, n_b, draws=40000, seed=7):
    """P(rate_b > rate_a) and expected relative lift, Beta(1,1) prior."""
    rnd = random.Random(seed)
    wins = 0; lift = 0.0
    for _ in range(draws):
        a = rnd.betavariate(1 + conv_a, 1 + n_a - conv_a)
        b = rnd.betavariate(1 + conv_b, 1 + n_b - conv_b)
        wins += b > a; lift += (b - a) / a if a > 0 else 0
    return wins / draws, lift / draws


if __name__ == "__main__":
    import json, sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "size":
        print(json.dumps({"per_variant": sample_size(float(sys.argv[2]), float(sys.argv[3]))}))
    elif cmd == "srm":
        c = [int(x) for x in sys.argv[2].split(",")]; w = [float(x) for x in sys.argv[3].split(",")]
        ok, p = srm(c, w); print(json.dumps({"ok": ok, "p": round(p, 6)}))
    elif cmd == "beats":
        a, na, b, nb = map(int, sys.argv[2:6]); pb, l = prob_beats(a, na, b, nb)
        print(json.dumps({"p_beats": round(pb, 4), "lift": round(l, 4)}))
    else:
        print("usage: stats.py size <baseline> <mde> | srm <c1,c2> <w1,w2> | beats <ca> <na> <cb> <nb>")
