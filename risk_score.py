"""Secret mission: a confidence-aware, reproducible risk score for the rows still marked Verify Manually (and every other row).
Every point comes from a named rule in SCHEMA, so the score can be recomputed and explained, and weak signals stay weak:
behaviour (App Privacy Report) can add at most 1 point and never moves a row to Remove by itself.
Usage: python risk_score.py   -> writes risk-scores.json and prints the ranked list"""
import json
from recommend import parse, recommend
from pathlib import Path

SCHEMA = {  # rule -> points
    "device_not_recognized": 3, "device_recognition_unsure": 2, "device_unused_six_months": 1, "device_use_unsure": 1,
    "photos_full_access": 2, "photos_unused_purpose": 2, "location_always": 2, "location_unexpected_or_unsure": 1,
    "behavior_context_present (max 1, context only)": 1,
}
CONF_WEIGHT = {"High": 1.0, "Medium": 0.8, "Low": 0.6}   # low-confidence evidence is down-weighted, not ignored


def score(rows):
    beh = {v[0] for k, v in rows.items() if k.startswith("R")}
    recs = {r[0]: r for r in recommend(rows)}
    out = []
    for k, v in rows.items():
        if k[0] not in "DPL": continue
        hits = []
        if k[0] == "D":
            rec, use = v[1].split(":")[-1].strip(), v[2].split(":")[-1].strip()
            hits += ["device_not_recognized"] if rec == "no" else ["device_recognition_unsure"] if rec == "unsure" else []
            hits += ["device_unused_six_months"] if use == "no" else ["device_use_unsure"] if use == "unsure" else []
        elif k[0] == "P":
            hits += ["photos_full_access"] if v[1] == "Full Access" else []
            hits += ["photos_unused_purpose"] if v[2].endswith("no") else []
        else:
            hits += ["location_always"] if v[1] == "Always" else []
            hits += ["location_unexpected_or_unsure"] if not v[2].endswith("yes") else []
        if v[0].split(" (")[0] in beh: hits.append("behavior_context_present (max 1, context only)")
        raw = sum(SCHEMA[h] for h in hits); conf = recs[k][3]
        out.append({"item": k, "what": v[0], "rules": hits, "raw_points": raw, "confidence": conf,
                    "score": round(raw * CONF_WEIGHT[conf], 1), "recommendation": recs[k][2]})
    return sorted(out, key=lambda r: (-r["score"], r["item"]))


if __name__ == "__main__":
    rows, _ = parse(Path("audit-notes.txt").read_text())
    s = score(rows); Path("risk-scores.json").write_text(json.dumps({"schema": SCHEMA, "confidence_weights": CONF_WEIGHT, "rows": s}, indent=1))
    for r in s: print(f"{r['score']:>4}  {r['item']:<3} {r['recommendation']:<15} {r['what']:<24} {', '.join(r['rules'])}")
