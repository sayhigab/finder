"""Select site-disjoint complete animal/empty pairs without reading photos."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from species_gate_selection import KNOWN, OTHER
from species_pilot_selection import PINNED, digest, eligible_rows

SEED = "finder-species-presence-heldout-v1"
LIMIT = 30


def rank(*fields):
    return hashlib.sha256(json.dumps([SEED, *fields], separators=(",", ":"),
                                    ensure_ascii=True).encode()).hexdigest()


def choose_pairs(eligible, previous, limit=LIMIT):
    excluded = {field: {r[field] for r in previous} for field in ("sequence", "image_id", "path")}
    previous_locations = {r["location"] for r in previous}
    rows, counts = [], {}
    for split in ("val", "test"):
        by_kind = {"animal": defaultdict(dict), "empty": defaultdict(dict)}
        for label in (*KNOWN, *OTHER[split], "empty"):
            kind = "empty" if label == "empty" else "animal"
            for row in eligible.get((split, label), []):
                if any(row[f] in values for f, values in excluded.items()):
                    continue
                if row["split"] != split or row["label"] != label or (row["bbox"] is None) != (kind == "empty"):
                    raise ValueError("Mismatched eligible row")
                event_rows = by_kind[kind][row["location"]]
                seq = row["sequence"]
                if seq not in event_rows or rank("frame", row["image_id"]) < rank("frame", event_rows[seq]["image_id"]):
                    event_rows[seq] = row
        locations = set(by_kind["animal"]) & set(by_kind["empty"])
        ranked = sorted(locations, key=lambda l: (l in previous_locations, rank("location", l)))
        selected = ranked[:limit]
        for loc in selected:
            animal, blank = (min(by_kind[k][loc].values(), key=lambda r: rank("event",r["sequence"]))
                             for k in ("animal", "empty"))
            if animal["sequence"] == blank["sequence"]:
                raise ValueError("Shared event")
            rows.extend([animal, blank])
        counts[split] = {"eligible_locations":len(locations),
                         "new_location_count":len(locations-previous_locations),
                         "selected_pairs":len(selected),
                         "selected_previous_locations":sum(l in previous_locations for l in selected),
                         "animal_labels":dict(Counter(r["label"] for r in rows if r["split"] == split and r["label"]!="empty"))}
    for field in ("sequence","image_id","path"):
        if len({r[field] for r in rows})!=len(rows):
            raise ValueError("Repeated "+field)
    for i in range(0,len(rows),2):
        if rows[i]["location"]!=rows[i+1]["location"]:
            raise ValueError("Mismatched pair")
    return rows, counts


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("metadata","previous-pilot","previous-gate","output"):
        p.add_argument("--"+field,type=Path,required=True)
    a=p.parse_args()
    previous=[]
    for file,pin in ((a.previous_pilot,"0cd1031523bb9e2ef014f45b36b114f61558a2b74a388dca2ea2631a6f95a594"),(a.previous_gate,"d2ac01d243dce9d902d676b8568558d37f5026ea6c7d6021b44cb96e76b174e0")):
        # Pilot digest is checked against the original published summary below.
        if digest(file) != pin:
            raise ValueError("Prior selection mismatch")
        previous.extend(json.loads(file.read_text()))
    wanted=set(KNOWN)|set(OTHER["val"])|set(OTHER["test"])
    eligible,groups,_=eligible_rows(a.metadata,wanted)
    rows,counts=choose_pairs(eligible,previous)
    if any(groups[r["location"]] != r["split"] for r in rows):
        raise ValueError("Wrong location split")
    a.output.mkdir()
    f=a.output/"selection.json"
    f.write_text(json.dumps(rows,sort_keys=True,indent=2)+"\n")
    summary={"seed":SEED,"source_sha256":PINNED,"selection_sha256":digest(f),
             "previous_pilot_sha256":digest(a.previous_pilot),"previous_gate_sha256":digest(a.previous_gate),"support":counts}
    (a.output/"summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,indent=2))

if __name__=="__main__":
    main()
