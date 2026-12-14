#!/usr/bin/env python3
"""Consistent reach/match/safety tiering from profile + school data.

Applies references/tiering-rubric.md mechanically. The output is a starting
point: adjust by at most one tier for essays, activities, hooks and context.

Usage:
    python tier_calculator.py input.json            # prints a markdown table
    python tier_calculator.py input.json --json     # machine-readable output
    python tier_calculator.py --example             # prints an example input

Input JSON:
{
  "profile": {"sat": 1480, "act": null, "gpa_unweighted": 3.85,
              "metric_value": 38},        # for formula schools: the student's
                                          # number in that school's metric
                                          # (IB points, Ontario avg, ATAR, ...)
  "schools": [
    {"name": "Example U", "system": "holistic", "admit_rate": 0.22,
     "sat_25": 1450, "sat_75": 1550, "act_25": 33, "act_75": 35,
     "gpa_avg": 3.9, "test_policy": "optional",   # optional|required|blind
     "selective_overlay": false},
    {"name": "Example UK", "system": "formula", "typical_offer": 38,
     "margin": 3, "eligible": true, "selective_overlay": false,
     "metric_value": 39}       # optional per-school override of the student's metric
  ]
}
"""
import argparse
import json
import sys

EXAMPLE = {
    "profile": {"sat": 1480, "gpa_unweighted": 3.85, "metric_value": 38},
    "schools": [
        {"name": "Highly selective U", "system": "holistic", "admit_rate": 0.05,
         "sat_25": 1500, "sat_75": 1570, "test_policy": "required"},
        {"name": "Selective U", "system": "holistic", "admit_rate": 0.35,
         "sat_25": 1380, "sat_75": 1500, "test_policy": "optional"},
        {"name": "Large public", "system": "holistic", "admit_rate": 0.70,
         "sat_25": 1200, "sat_75": 1380},
        {"name": "UK uni (IB 38 typical)", "system": "formula", "typical_offer": 38, "margin": 3},
        {"name": "UK medicine", "system": "formula", "typical_offer": 38, "margin": 3,
         "selective_overlay": True},
    ],
}

TIERS = ["Reach", "Match", "Safety"]


def stat_position(value, lo, hi):
    if value is None or lo is None or hi is None:
        return None
    if value > hi:
        return "above"
    if value >= lo:
        return "within"
    return "below"


def holistic(profile, s):
    reasons = []
    rate = s.get("admit_rate")
    pos = None
    sat, act = profile.get("sat"), profile.get("act")
    sat_pos = stat_position(sat, s.get("sat_25"), s.get("sat_75"))
    act_pos = stat_position(act, s.get("act_25"), s.get("act_75"))
    order = {"below": 0, "within": 1, "above": 2}
    positions = [p for p in (sat_pos, act_pos) if p]
    if positions:
        pos = max(positions, key=lambda p: order[p])
        reasons.append(f"test {pos} middle-50% ({s.get('sat_25')}-{s.get('sat_75')} SAT)" if sat_pos
                       else f"test {pos} middle-50% (ACT {s.get('act_25')}-{s.get('act_75')})")
    gpa, gavg = profile.get("gpa_unweighted"), s.get("gpa_avg")
    if gpa is not None and gavg is not None:
        if gpa >= gavg:
            reasons.append(f"GPA {gpa} >= school avg {gavg}")
            pos = pos or "within"
        elif gpa >= gavg - 0.15:
            reasons.append(f"GPA {gpa} near avg {gavg}")
            pos = pos or "within"
        else:
            reasons.append(f"GPA {gpa} below avg {gavg}")
            if pos == "above":
                pos = "within"
            elif pos is None:
                pos = "below"
    if pos == "below" and s.get("test_policy") == "optional" and sat_pos == "below":
        reasons.append("consider NOT submitting the score (test-optional)")
    if pos is None:
        pos = "within"
        reasons.append("no comparable stats; assumed typical")

    if rate is None:
        return "Unknown", "n/a", reasons + ["admit rate missing - look it up"]
    reasons.insert(0, f"admit rate {rate:.0%}")

    if rate < 0.15:
        tier = "Reach"
        band = "under ~10%" if rate < 0.10 else "~10-20%"
        if pos == "below":
            band = "well under 10%" if rate < 0.10 else "under ~10%"
        reasons.append("<15% admit: reach for every applicant")
    elif rate < 0.30:
        tier = "Match" if pos == "above" else "Reach"
        band = "30-50%" if tier == "Match" else ("15-30%" if pos == "within" else "under 15%")
    elif rate < 0.55:
        tier = {"above": "Match", "within": "Match", "below": "Reach"}[pos]
        band = {"above": "50-70%", "within": "35-55%", "below": "15-35%"}[pos]
    else:
        tier = {"above": "Safety", "within": "Match", "below": "Match"}[pos]
        band = {"above": "80%+", "within": "60-80%", "below": "40-60%"}[pos]
    if s.get("selective_overlay") and tier != "Reach":
        tier, band = "Reach", "10-30%"
        reasons.append("impacted/capped program overlay")
    return tier, band, reasons


def formula(profile, s):
    reasons = []
    if s.get("eligible") is False:
        return "Ineligible", "0% until fixed", ["missing a required subject/test/English minimum"]
    value = s.get("metric_value", profile.get("metric_value"))
    offer = s.get("typical_offer")
    margin = s.get("margin", 0)
    lower_is_better = s.get("lower_is_better", False)  # e.g. German Abitur
    if value is None or offer is None:
        return "Unknown", "n/a", ["need student's grade and the typical offer in the same metric"]
    diff = (offer - value) if lower_is_better else (value - offer)
    reasons.append(f"student {value} vs typical offer {offer}")
    if diff >= margin and margin > 0:
        tier, band = "Safety", "80%+"
    elif diff >= 0:
        tier, band = "Match", "50-75%"
    else:
        tier, band = "Reach", "15-40%"
        reasons.append("below typical offer; offers rarely go lower at selective courses")
    if s.get("selective_overlay"):
        tier, band = "Reach", "10-30%"
        reasons.append("selective overlay (Oxbridge/medicine/capped): reach even at offer")
    return tier, band, reasons


def run(data):
    profile = data.get("profile", {})
    rows = []
    for s in data.get("schools", []):
        fn = formula if s.get("system") == "formula" else holistic
        tier, band, reasons = fn(profile, s)
        rows.append({"name": s.get("name", "?"), "tier": tier, "band": band, "reasons": reasons})
    counts = {t: sum(r["tier"] == t for r in rows) for t in TIERS}
    warnings = []
    if counts["Safety"] == 0:
        warnings.append("No safety school - add at least one affordable, likely admit.")
    if rows and counts["Reach"] > len(rows) / 2:
        warnings.append("More than half the list is reach - add matches.")
    if any(r["tier"] == "Ineligible" for r in rows):
        warnings.append("Some schools are ineligible until a requirement is fixed.")
    return {"schools": rows, "counts": counts, "warnings": warnings}


def to_markdown(res):
    out = ["| School | Tier | Rough chance | Basis |", "|---|---|---|---|"]
    for r in res["schools"]:
        out.append(f"| {r['name']} | {r['tier']} | {r['band']} | {'; '.join(r['reasons'])} |")
    c = res["counts"]
    out.append("")
    out.append(f"Balance: {c['Reach']} reach / {c['Match']} match / {c['Safety']} safety")
    for w in res["warnings"]:
        out.append(f"- Warning: {w}")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", nargs="?", help="path to input JSON")
    ap.add_argument("--json", action="store_true", help="output JSON")
    ap.add_argument("--example", action="store_true", help="print example input")
    a = ap.parse_args()
    if a.example:
        print(json.dumps(EXAMPLE, indent=2))
        return
    if not a.input:
        ap.error("input JSON required (or --example)")
    with open(a.input) as f:
        data = json.load(f)
    res = run(data)
    print(json.dumps(res, indent=2) if a.json else to_markdown(res))


if __name__ == "__main__":
    sys.exit(main())
