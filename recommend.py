"""Read-only recommendations from the redacted inventory (deterministic). Same rules the guide's prompt asks Claude to follow:
only Keep / Reduce / Remove / Verify Manually; owner answers are statements, never machine dates; a contacted domain alone never
justifies Remove. Usage: python recommend.py [audit-notes.txt] -> prints the Markdown table, writes recommendations.json"""
import json, re, sys
from pathlib import Path

ALLOWED = {"Keep", "Reduce", "Remove", "Verify Manually"}


def parse(text):
    rows = {}
    for line in text.splitlines():
        m = re.match(r"^(D|P|L|R)(\d+) \| (.+)$", line.strip())
        if m: rows[m.group(1) + m.group(2)] = [x.strip() for x in m.group(3).split("|")]
    counts = dict(re.findall(r"(\w+)=(\d+)", re.search(r"BASELINE COUNTS:(.*)", text).group(1)))
    return rows, {k: int(v) for k, v in counts.items()}


def ans(field): return field.split(":")[-1].strip()


def recommend(rows):
    behaviour = {v[0]: v[1] for k, v in rows.items() if k.startswith("R")}
    out = []
    for k, v in rows.items():
        if k.startswith("D"):
            rec, use = ans(v[1]), ans(v[2])
            if rec == "yes" and use == "yes": r, c = "Keep", "High"
            elif rec == "yes" and use == "no": r, c = "Remove", "Medium"
            else: r, c = "Verify Manually", "Low"
            ev = f"{v[0]}; owner recognizes: {rec}; owner says used in six months: {use}"
            out.append((k, ev, r, c, "Confirm before removing: removal ends iCloud and Find My access for that device"))
        elif k.startswith("P"):
            app, label, use = v[0], v[1], ans(v[2])
            if use == "no": r, c = "Remove", "High"
            elif label == "Full Access" and use == "rarely": r, c = "Reduce", "Medium"
            else: r, c = "Keep", "High"
            ctx = f"; behavior context: {behaviour[app.split(' (')[0]]}" if app.split(" (")[0] in behaviour else ""
            out.append((k, f"{app}: {label}; owner still uses: {use}{ctx}", r, c, "Owner approves in Settings > Privacy > Photos"))
        elif k.startswith("L"):
            app, label, exp = v[0], v[1], ans(v[2])
            if label == "Always" and exp == "no": r, c = "Reduce", "High"
            elif label == "Always": r, c = "Verify Manually", "Low"
            else: r, c = "Keep", "High"
            out.append((k, f"{app}: {label}; owner expects background location: {exp}", r, c, "Owner approves in Location Services"))
    assert all(r[2] in ALLOWED for r in out)
    return out


def main(path="audit-notes.txt"):
    rows, counts = parse(Path(path).read_text())
    recs = recommend(rows)
    L = ["| Item | Evidence | Recommendation | Confidence | Owner check |", "|---|---|---|---|---|"]
    L += [f"| {' | '.join(r)} |" for r in recs]
    L += ["", "Baseline counts: " + ", ".join(f"{k}={v}" for k, v in counts.items()),
          "App Privacy Report rows are behavior context only: a contacted domain shows contact, not tracking.",
          "Changes for the owner to consider: " + "; ".join(f"{r[0]} → {r[2]}" for r in recs if r[2] in ("Remove", "Reduce"))]
    Path("recommendations.json").write_text(json.dumps([dict(zip(["item", "evidence", "recommendation", "confidence", "owner_check"], r)) for r in recs], indent=1))
    print("\n".join(L)); return recs, counts


if __name__ == "__main__":
    main(*sys.argv[1:])
