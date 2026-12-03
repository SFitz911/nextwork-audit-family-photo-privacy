"""After the owner applies only the approved changes, recount the same four categories from the after-state notes."""
import sys
from pathlib import Path
from recommend import parse

def counts(path):
    rows, _ = parse(Path(path).read_text())
    d = [v for k, v in rows.items() if k[0] == "D"]; p = [v for k, v in rows.items() if k[0] == "P"]; l = [v for k, v in rows.items() if k[0] == "L"]
    return {"devices": len(d), "photos_full_access": sum(v[1] == "Full Access" for v in p), "location_always": sum(v[1] == "Always" for v in l),
            "unrecognized_devices": sum(v[1].endswith("no") for v in d)}

if __name__ == "__main__":
    b, a = counts(sys.argv[1]), counts(sys.argv[2])
    for k in b: print(f"{k:<22} before {b[k]}  after {a[k]}")
