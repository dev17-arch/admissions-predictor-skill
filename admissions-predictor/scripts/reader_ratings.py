#!/usr/bin/env python3
"""Estimate a Harvard-style Overall reader rating from category ratings.

Ratings use the SFFA v. Harvard reading-procedure scale (1 = best) with
optional +/- modifiers, e.g. "2+", "3-". See references/reader-ratings.md.

Usage:
    python reader_ratings.py --academic 2+ --extracurricular 2 --athletic 4 \
        --personal 3+ --support 2 --admit-rate 0.05
    python reader_ratings.py ratings.json [--json]

ratings.json: {"academic": "2+", "extracurricular": "2", "athletic": "4",
               "personal": "3+", "support": ["2", "3+", "3+"],
               "recruited_athlete": false, "admit_rate": 0.05}

The result is a heuristic for explanation and gap-finding, not a prediction of
any specific college's decision.
"""
import argparse
import json
import re
import sys

ORDER = ["1", "2+", "2", "2-", "3+", "3", "3-", "4", "5"]


def parse(r):
    """'2+' -> 1.7, '2' -> 2.0, '2-' -> 2.3. Returns None for blank."""
    if r is None or str(r).strip() == "":
        return None
    m = re.fullmatch(r"\s*([1-6])\s*([+-]?)\s*", str(r))
    if not m:
        raise ValueError(f"bad rating {r!r}; use 1-6 with optional + or -")
    v = float(m.group(1))
    return v - 0.3 if m.group(2) == "+" else v + 0.3 if m.group(2) == "-" else v


def label(v):
    """Numeric -> nearest Overall label on the 1..5 scale."""
    pts = {"1": 1.0, "2+": 1.7, "2": 2.0, "2-": 2.3, "3+": 2.7, "3": 3.0,
           "3-": 3.3, "4": 4.0, "5": 5.0}
    return min(pts, key=lambda k: abs(pts[k] - v))


def estimate(d):
    notes = []
    a = parse(d.get("academic"))
    e = parse(d.get("extracurricular"))
    p = parse(d.get("personal"))
    ath = parse(d.get("athletic"))
    sup = d.get("support") or []
    if isinstance(sup, str):
        sup = [sup]
    sup_vals = [parse(s) for s in sup if parse(s) is not None]

    # EC/athletic 5 and 6 are circumstance codes: treat as neutral-solid (3)
    if e is not None and e >= 5:
        notes.append("Extracurricular 5/6 is a circumstance code; treated as a neutral 3.")
        e = 3.0
    core = {"academic": a, "extracurricular": e, "personal": p}
    missing = [k for k, v in core.items() if v is None]
    if missing:
        notes.append(f"Missing {', '.join(missing)}; assumed 3.")
    a, e, p = (3.0 if v is None else v for v in (a, e, p))

    # Weighted base: academic & personal weigh most; EC close behind.
    base = 0.36 * a + 0.30 * e + 0.34 * p
    if sup_vals:
        s = sum(sup_vals) / len(sup_vals)
        base = 0.9 * base + 0.1 * s
        if min(sup_vals) >= 3.7:
            notes.append("A weak/negative recommendation drags the whole file down.")

    # Spike: a 1 in Academic or EC (or national athletics) lifts the Overall.
    spikes = [k for k, v in (("academic", a), ("extracurricular", e)) if v <= 1.0]
    if ath is not None and ath <= 1.0:
        spikes.append("athletic")
    if spikes:
        base = min(base, 2.0) - 0.2
        notes.append(f"Spike in {', '.join(spikes)} lifts the Overall.")

    # Weak core category caps the Overall.
    worst = max(a, e, p)
    if worst >= 4.0:
        base = max(base, 3.0)
        notes.append("A 4 in Academic, Extracurricular or Personal is rarely admitted at the most selective schools.")

    recruited = bool(d.get("recruited_athlete"))
    if recruited:
        notes.append("Recruited athlete: coach support changes odds far more than these ratings show.")

    overall = label(max(1.0, min(5.0, base)))

    # Weakest core category = main gap for selective schools.
    gap = max(core.keys(), key=lambda k: {"academic": a, "extracurricular": e, "personal": p}[k])
    target_gap = {"academic": a, "extracurricular": e, "personal": p}[gap]
    if target_gap <= 2.0 and spikes:
        gap_msg = "All core ratings are 2 or better with a spike: competitive on paper; essays and recommendations decide."
    else:
        gap_msg = (f"Weakest core rating is {gap} ({label(target_gap)}); "
                   "the elite-school target is 2 or better in all three with one near 1.")

    rate = d.get("admit_rate")
    chance = None
    if rate is not None:
        idx = ORDER.index(overall)
        if rate < 0.10:
            bands = ["40%+", "20-35%", "10-20%", "5-12%", "under 5%", "well under 5%",
                     "well under 5%", "~0%", "~0%"]
        elif rate < 0.25:
            bands = ["70%+", "50-70%", "35-55%", "20-35%", "10-20%", "under 10%",
                     "under 10%", "under 5%", "~0%"]
        else:
            bands = ["85%+", "70%+", "55-75%", "40-60%", "30-50%", "20-40%",
                     "15-30%", "under 15%", "under 5%"]
        chance = bands[idx]
        if recruited:
            chance += " (much higher if a coach is supporting the application)"

    return {"overall": overall, "overall_numeric": round(base, 2),
            "chance_band": chance, "main_gap": gap_msg, "notes": notes}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", nargs="?", help="ratings JSON file")
    for k in ("academic", "extracurricular", "athletic", "personal"):
        ap.add_argument(f"--{k}")
    ap.add_argument("--support", nargs="*", help="teacher/counselor ratings")
    ap.add_argument("--admit-rate", type=float)
    ap.add_argument("--recruited-athlete", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.input:
        with open(a.input) as f:
            d = json.load(f)
    else:
        d = {"academic": a.academic, "extracurricular": a.extracurricular,
             "athletic": a.athletic, "personal": a.personal, "support": a.support,
             "admit_rate": a.admit_rate, "recruited_athlete": a.recruited_athlete}
    r = estimate(d)
    if a.json:
        print(json.dumps(r, indent=2))
        return
    print(f"Estimated Overall: {r['overall']}  (numeric {r['overall_numeric']})")
    if r["chance_band"]:
        print(f"Rough chance: {r['chance_band']}")
    print(r["main_gap"])
    for n in r["notes"]:
        print(f"- {n}")


if __name__ == "__main__":
    sys.exit(main())
