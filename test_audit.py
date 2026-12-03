import json, re, subprocess, sys
from pathlib import Path
from recommend import parse, recommend, ALLOWED
from risk_score import score, SCHEMA
from recount import counts

ROWS, BASE = parse(Path("audit-notes.txt").read_text())

def test_only_allowed_recommendations_and_no_invented_dates():
    recs = recommend(ROWS)
    assert {r[2] for r in recs} <= ALLOWED and len(recs) == 13
    assert not any(re.search(r"\b20\d\d-\d\d-\d\d\b|last seen", " ".join(r)) for r in recs)

def test_domain_contact_alone_never_removes():
    rows = dict(ROWS); rows["P9"] = ["App E (coupon app)", "Limited Access", "owner still uses for its purpose: yes"]
    assert dict((r[0], r[2]) for r in recommend(rows))["P9"] == "Keep"

def test_unresolved_rows_stay_verify_manually():
    assert {r[0] for r in recommend(ROWS) if r[2] == "Verify Manually"} == {"D4", "D5", "L3"}

def test_risk_score_is_reproducible_and_explained():
    a, b = score(ROWS), score(ROWS)
    assert a == b
    for r in a:
        assert r["raw_points"] == sum(SCHEMA[h] for h in r["rules"])
        assert sum("behavior" in h for h in r["rules"]) <= 1

def test_recount_matches_baseline_and_after_state():
    assert counts("audit-notes.txt") == BASE
    assert counts("audit-notes-after.txt") == {"devices": 4, "photos_full_access": 1, "location_always": 1, "unrecognized_devices": 1}
